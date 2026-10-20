"""Audit cached public Marin artifacts without executing or extracting archive code.

Run with Python 3.14 (tar.zst support). Parquet inspection was performed separately.
This script performs no network requests and does not infer missing labels.
"""
import collections
import csv
import hashlib
import json
from pathlib import Path
import tarfile

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "research/cache/marin-audit"
OUT = ROOT / "experiments/data-audits/results"


def jsonl(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def main():
    OUT.mkdir(exist_ok=True)
    audit = {}
    swe = []
    for path in sorted(CACHE.glob("swezero-*.jsonl")):
        rows = jsonl(path)
        counts = collections.Counter(row["task"] for row in rows)
        swe.append(dict(file=path.name, rows=len(rows), tasks=len(counts),
                        duplicate_task_rows=len(rows)-len(counts),
                        rewards=dict(collections.Counter(str(r["reward"]) for r in rows))))
    audit["swe_zero"] = swe
    mixed, id_sets = [], []
    for path in sorted(CACHE.glob("mixed-global*.jsonl")):
        rows = jsonl(path)
        ids = [r["env_extras"]["extra_info"]["nemotron_ultra"]["uuid"] for r in rows]
        id_sets.append(set(ids))
        mixed.append(dict(file=path.name, rows=len(rows), unique_uuids=len(set(ids)),
                          exceptions=dict(collections.Counter(str(r["exception_type"]) for r in rows))))
    audit["mixed_rlvr"] = dict(runs=mixed, shared_uuids=len(set.intersection(*id_sets)),
                                warning="Token reward arrays are not independent attempts or binary correctness labels.")
    stage_e = []
    banks = {}
    for path in sorted(CACHE.glob("stageE-*.jsonl")):
        rows = jsonl(path)
        stage_e.append(dict(file=path.name, rows=len(rows), unique_docs=len({r["doc_hash"] for r in rows}),
                            filters=dict(collections.Counter(r["filter"] for r in rows))))
        if "gsm8k" in path.name:
            arm = path.name.split("_")[1]
            banks[arm] = {r["doc_hash"]: r["exact_match"] for r in rows if r["filter"] == "flexible-extract"}
    common = set.intersection(*(set(b) for b in banks.values()))
    audit["delphi_stage_e"] = dict(files=stage_e, shared_gsm8k_docs=len(common),
                                    warning="GSM8K filters reuse completions; MATH500 files lack explicit correctness fields.")
    with (OUT / "marin_delphi_gsm8k_flexible.csv").open("w") as stream:
        writer = csv.writer(stream)
        arms = sorted(banks)
        writer.writerow(["doc_hash", *arms])
        writer.writerows([doc, *(banks[a][doc] for a in arms)] for doc in sorted(common))
    archive = CACHE / "sft-repro-thinking-step630-nemotron-terminal-step1888-openthoughts-tblite-2026-08-13.tar.zst"
    trials, trajectories = [], 0
    with tarfile.open(archive, "r:*") as stream:
        for member in stream:
            if not member.isfile():
                continue
            if member.name.endswith("/agent/trajectory.json"):
                trajectories += 1
            if member.name.endswith("/result.json"):
                row = json.load(stream.extractfile(member))
                if "task_name" not in row:
                    continue
                reward = ((row.get("verifier_result") or {}).get("rewards") or {}).get("reward")
                trials.append(dict(task=row["task_name"], member=member.name, reward=reward,
                                   exception=(row.get("exception_info") or {}).get("exception_type")))
    with (OUT / "marin_harbor_300_trials.csv").open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=["task", "member", "reward", "exception"])
        writer.writeheader()
        writer.writerows(trials)
    counts = collections.Counter(r["task"] for r in trials)
    audit["harbor_bank"] = dict(trials=len(trials), tasks=len(counts), trajectories=trajectories,
                                 attempts_per_task=dict(collections.Counter(counts.values())),
                                 scored=sum(r["reward"] is not None for r in trials),
                                 full_reward=sum(r["reward"] == 1 for r in trials),
                                 exceptions=dict(collections.Counter(str(r["exception"]) for r in trials)))
    audit["source_hashes"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in CACHE.iterdir() if p.is_file() and p.suffix in {".jsonl", ".zst", ".parquet"}}
    (OUT / "marin_data_audit.json").write_text(json.dumps(audit, indent=2)+"\n")
    print(json.dumps({k: v for k, v in audit.items() if k != "source_hashes"}, indent=2))


if __name__ == "__main__":
    main()
