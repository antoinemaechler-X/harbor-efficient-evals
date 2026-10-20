"""Inspect cached candidate banks without changing timeout labels or regrading.

The pass@128 archive is inspected as data only: no archive code is executed.
"""
import collections
import csv
import hashlib
import json
from pathlib import Path
import re
import tarfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "results"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_new_json(path, data):
    blob = (json.dumps(data, indent=2) + "\n").encode()
    if path.exists() and path.read_bytes() != blob:
        raise FileExistsError(f"Preserve completed evidence: {path}")
    if not path.exists():
        path.write_bytes(blob)


def openthoughts():
    path = ROOT / "experiments/data-audits/results/openthoughts_trials.csv"
    with path.open() as stream:
        rows = [r for r in csv.DictReader(stream) if r["repo"].startswith("DCAgent2/eval-laion_100k_")]
    model_rows = collections.defaultdict(list)
    for row in rows:
        if row["conflicting_results"] != "False":
            raise ValueError("Conflicting raw labels require reconciliation")
        model_rows[row["model"]].append(row)
    tasks = sorted(set.intersection(*[{r["task"] for r in rs} for rs in model_rows.values()]))
    outputs = []
    for model, rs in sorted(model_rows.items()):
        by_task = collections.defaultdict(list)
        for row in rs:
            if row["task"] in tasks:
                by_task[row["task"]].append(row)
        low, high = [], []
        for task, attempts in sorted(by_task.items()):
            numeric = [float(r["score"]) for r in attempts if r["score"] != ""]
            if any(x not in (0., 1.) for x in numeric):
                raise ValueError("Unknown bounded-score semantics")
            low.append(sum(numeric)/len(attempts))
            high.append((sum(numeric)+len(attempts)-len(numeric))/len(attempts))
        subset = [r for rs in by_task.values() for r in rs]
        numeric = [float(r["score"]) for r in subset if r["score"] != ""]
        outputs.append(dict(model=model, tasks=len(tasks), attempts=len(subset),
                            observed_numeric_attempts=len(numeric),
                            unknown_attempts=len(subset)-len(numeric),
                            equal_task_lower_bound=sum(low)/len(tasks),
                            equal_task_upper_bound=sum(high)/len(tasks),
                            numeric_only_attempt_mean=sum(numeric)/len(numeric),
                            outcome_counts=dict(collections.Counter(r["result"] for r in subset)),
                            source_repositories=sorted({r["repo"] for r in subset})))
    return dict(source=str(path.relative_to(ROOT)), source_sha256=sha(path),
                estimand="Equal-task mean of recorded attempt scores on 87 shared task names; unscored results bounded in [0,1].",
                warning="Task names do not establish revision identity. Bounds leave timeout semantics unresolved; numeric-only mean targets a selected subset.",
                models=len(model_rows), all_attempts=len(rows), shared_task_names=tasks, by_model=outputs)


def delphi():
    cache = ROOT / "research/cache/marin-audit"
    archive_path = cache / "delphi-full.tar.gz"
    anchor_path = cache / "stageE-gsm8k2k_base_samples.jsonl"
    anchor = {}
    for line in anchor_path.read_text().split("\n"):
        if not line.strip():
            continue
        row = json.loads(line)
        if row["filter"] == "flexible-extract":
            anchor[row["doc_id"]] = row
    expected_gold = [str(anchor[i]["doc"]["answer"]).split("#### ")[-1].strip().replace(",", "") for i in range(1319)]
    prefix = "rl-scaling-laws-6279/pass_at_k_sft_evals/gsm8k/"
    models = []
    with tarfile.open(archive_path, "r:gz") as archive:
        members = {m.name:m for m in archive.getmembers()}
        driver_path = "rl-scaling-laws-6279/pass_at_k_sft_evals/passatk_driver.py"
        driver = archive.extractfile(driver_path).read()
        for name in sorted(members):
            if not name.startswith(prefix+"delphi-") or not name.endswith("/samples.jsonl"):
                continue
            blob = archive.extractfile(name).read()
            rows = [json.loads(line) for line in blob.splitlines()]
            summary_name = name.rsplit("/",1)[0] + "/passatk_results.json"
            if summary_name not in members:
                raise ValueError("Missing aggregate metadata")
            protocol = json.load(archive.extractfile(summary_name))
            if len(rows) != 1319 or any(r["n"] != 128 for r in rows):
                raise ValueError("Incomplete completion-count matrix")
            gold_equal = [r["gold"] for r in rows] == expected_gold
            score = sum(r["c_flex"]/r["n"] for r in rows)/len(rows)
            models.append(dict(model=name.split("/")[-2], rows=len(rows), generations_per_item=128,
                               member=name, sample_sha256=hashlib.sha256(blob).hexdigest(),
                               gold_sequence_matches_doc_id_anchor=gold_equal,
                               flexible_pass1=score,
                               aggregate_matches=abs(score-protocol["pass@1_flex"])<1e-12,
                               protocol={k:protocol[k] for k in ["temperature","top_p","apply_chat_template","max_model_len","max_gen_toks"]}))
    return dict(archive=str(archive_path.relative_to(ROOT)), archive_sha256=sha(archive_path),
                archive_bytes=archive_path.stat().st_size,
                revision="39739677eab9c8532bd9e91338b24e9e37d4e03d",
                url="https://huggingface.co/datasets/penfever/delphi-rl-scaling-laws-6279-evals/resolve/39739677eab9c8532bd9e91338b24e9e37d4e03d/delphi-rl-scaling-laws-6279_evals_2026-06-20.tar.gz",
                driver_sha256=hashlib.sha256(driver).hexdigest(),
                anchor=str(anchor_path.relative_to(ROOT)), anchor_sha256=sha(anchor_path),
                alignment="Archived driver uses unshuffled GSM8K test order; every gold sequence matches 1319 doc_ids in independently hashed Stage-E anchor. Prompt/doc hashes absent in this archive, so identity remains inferred, not cryptographically established.",
                replay_status="Feasibility audit only; not pooled with binary single-attempt results.",
                models=models)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    for name, result in [("openthoughts_partial_identification",openthoughts()),
                         ("delphi_pass128_feasibility",delphi())]:
        write_new_json(OUT / (name + ".json"), result)
        print(name, "completed")
