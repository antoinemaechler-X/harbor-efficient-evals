#!/usr/bin/env python3
"""Normalize pinned public DeepSWE v1.1 results without running an agent.

This is a data audit, not FAQ execution. The publisher's declared scored
outcomes and raw verifier rewards remain separate. Completed outputs are immutable.
"""
from __future__ import annotations

import argparse
import collections
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import statistics

TRIALS_URL = "https://deepswe.datacurve.ai/artifacts/v1.1/trials.json"
LEADERBOARD_URL = "https://deepswe.datacurve.ai/artifacts/v1.1/leaderboard-live.json"
TRIALS_SHA256 = "310cb428fe8914cff21b8edcb0b17256884efca55666bd6d6646d223c77d2ce6"
LEADERBOARD_SHA256 = "a7c15d66288fd249c020b9931c017b92d1a3b90e480b3ff34974b752bd030019"


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def declared_score(row):
    """Use an explicit publisher disposition, never missing => zero."""
    if row["included_in_score"] is not True:
        if row["outcome"] != "excluded_error":
            raise ValueError("Unrecognized excluded disposition")
        return None
    if row["outcome"] not in ("pass", "fail"):
        raise ValueError("Included row lacks an explicit scored outcome")
    score = int(row["outcome"] == "pass")
    for field in ("score_value", "reward"):
        if row.get(field) is not None and row[field] != score:
            raise ValueError(f"{field} contradicts publisher outcome")
    if row.get("passed") is not None and bool(row["passed"]) != bool(score):
        raise ValueError("passed contradicts outcome")
    return score


def csv_bytes(fields, rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def normalize(rows, leaderboard, expected_tasks=None):
    if len({r["trial_name"] for r in rows}) != len(rows):
        raise ValueError("Duplicate trial names")
    tasks = sorted({r["task_name"] for r in rows})
    if expected_tasks is not None and set(tasks) != set(expected_tasks):
        raise ValueError("Trial task IDs differ from pinned task inventory")
    groups = collections.defaultdict(list)
    cells = collections.defaultdict(list)
    for row in rows:
        if row["source"] != "deep-swe" or row["eval_scope"] != "full":
            raise ValueError("Unexpected benchmark or scope")
        r = dict(row, declared_score=declared_score(row))
        groups[r["config"]].append(r)
        cells[r["config"], r["task_name"]].append(r)
    boards = {r["config"]: r for r in leaderboard["rows"]}
    if set(boards) != set(groups):
        raise ValueError("Configuration inventories differ")
    summaries, complete, raw_complete = [], [], []
    for config in sorted(groups):
        rs = groups[config]
        for key in ("model", "provider", "harness", "reasoning_effort", "metrics_source"):
            if len({r.get(key) for r in rs}) != 1:
                raise ValueError(f"Mixed {key} within {config}")
        scored = [r for r in rs if r["declared_score"] is not None]
        counts = collections.Counter(r["task_name"] for r in scored)
        n_passed = sum(r["declared_score"] for r in scored)
        board = boards[config]
        if (len(scored), n_passed) != (board["n_attempted"], board["n_passed"]):
            raise ValueError("Counts disagree with official leaderboard")
        if abs(n_passed / len(scored) - board["pass_rate"]) > 1e-12:
            raise ValueError("Score disagrees with official leaderboard")
        full = len(counts) == len(tasks) and set(counts.values()) == {4}
        raw_full = full and all(r.get("reward") in (0, 1) for r in scored)
        if full:
            complete.append(config)
        if raw_full:
            raw_complete.append(config)
        summary = {k: rs[0].get(k) for k in ("model", "provider", "harness", "reasoning_effort", "metrics_source")}
        summary.update(config=config, n_trials=len(rs), n_scored=len(scored), n_passed=n_passed,
                       n_excluded=len(rs)-len(scored), n_scored_tasks=len(counts),
                       scored_attempts_per_task=dict(sorted(collections.Counter(counts.values()).items())),
                       published_pass_rate=board["pass_rate"],
                       complete_four_scores=full, complete_four_raw_rewards=raw_full,
                       n_included_null_score_value=sum(r.get("score_value") is None for r in scored),
                       n_included_null_reward=sum(r.get("reward") is None for r in scored),
                       error_categories=dict(collections.Counter(r.get("error_category") or "none" for r in rs)),
                       n_has_trajectory=sum(bool(r.get("has_trajectory")) for r in rs),
                       duration_mean_seconds=statistics.mean(r["agent_duration_seconds"] for r in rs),
                       duration_median_seconds=statistics.median(r["agent_duration_seconds"] for r in rs),
                       cost_basis=board.get("cost_basis"))
        summaries.append(summary)
    # Local ordinals are within-task timestamp order, NOT synchronized run IDs.
    for rs in cells.values():
        rs.sort(key=lambda r: (r.get("started_at") or "", r["trial_name"]))
        score_ordinal = 0
        for ordinal, r in enumerate(rs, 1):
            r["recorded_attempt_ordinal"] = ordinal
            if r["declared_score"] is not None:
                score_ordinal += 1
                r["scored_attempt_ordinal"] = score_ordinal
            else:
                r["scored_attempt_ordinal"] = None
    return tasks, groups, cells, summaries, complete, raw_complete


def write_outputs(output, rows, leaderboard, task_inventory, inputs):
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite {output}")
    expected = [x["path"].split("/")[1] for x in task_inventory["tree"]
                if x["path"].startswith("tasks/") and x["path"].endswith("/task.toml")]
    tasks, groups, cells, summaries, complete, raw_complete = normalize(rows, leaderboard, expected)
    output.mkdir(parents=True)
    configs = sorted(groups)
    allrows = [r for config in configs for task in tasks for r in cells[config, task]]
    fields = ["trial_name", "task_name", "config", "model", "provider", "harness", "reasoning_effort",
              "run_attempt", "recorded_attempt_ordinal", "scored_attempt_ordinal", "included_in_score",
              "declared_score", "reward", "score_value", "outcome", "errored", "error_category",
              "exception", "metrics_source", "has_trajectory", "cost_usd", "n_agent_steps",
              "started_at", "finished_at", "agent_duration_seconds", "trial_duration_seconds"]
    (output / "trials.csv.gz").write_bytes(gzip.compress(csv_bytes(fields, allrows), mtime=0))

    def scored(config, task):
        return [r for r in cells[config, task] if r["declared_score"] is not None]

    def write_matrix(filename, conditions, value):
        matrix = [dict(task_id=task, **{c: value(c, task) for c in conditions}) for task in tasks]
        (output / filename).write_bytes(csv_bytes(["task_id"] + conditions, matrix))

    write_matrix("all_observed_task_means.csv", configs,
                 lambda c, t: statistics.mean(r["declared_score"] for r in scored(c, t)) if scored(c, t) else None)
    write_matrix("scored_attempt_counts.csv", configs, lambda c, t: len(scored(c, t)))
    write_matrix("complete_four_task_means.csv", complete,
                 lambda c, t: statistics.mean(r["declared_score"] for r in scored(c, t)))
    write_matrix("raw_reward_complete_task_means.csv", raw_complete,
                 lambda c, t: statistics.mean(r["reward"] for r in scored(c, t)))
    for filename, key in (("complete_four_attempts.csv", "declared_score"),
                          ("complete_four_raw_rewards.csv", "reward")):
        matrix = [dict(task_id=task, scored_attempt_ordinal=i+1,
                       **{c: scored(c, task)[i].get(key) for c in complete})
                  for task in tasks for i in range(4)]
        (output / filename).write_bytes(csv_bytes(["task_id", "scored_attempt_ordinal"] + complete, matrix))
    (output / "conditions.json").write_text(json.dumps(summaries, indent=2) + "\n")
    simple_fields = ["config", "model", "provider", "harness", "reasoning_effort", "metrics_source", "n_trials",
                     "n_scored", "n_passed", "n_excluded", "n_scored_tasks", "published_pass_rate",
                     "complete_four_scores", "complete_four_raw_rewards", "n_included_null_score_value",
                     "n_included_null_reward", "n_has_trajectory", "duration_mean_seconds", "duration_median_seconds"]
    (output / "conditions.csv").write_bytes(csv_bytes(simple_fields, summaries))
    cohorts = {"all_configurations": configs, "complete_four_recorded_scores": complete,
               "complete_four_raw_rewards": raw_complete,
               "complete_four_trial_summary_only": [c for c in complete if groups[c][0]["metrics_source"] == "trial_summary"]}
    (output / "cohorts.json").write_text(json.dumps(cohorts, indent=2) + "\n")
    counts = {"tasks": len(tasks), "trials": len(allrows), "configurations": len(configs),
              "models": len({r["model"] for r in allrows}),
              "scored_trials": sum(r["declared_score"] is not None for r in allrows),
              "excluded_trials": sum(r["declared_score"] is None for r in allrows),
              "complete_four_configurations": len(complete),
              "complete_four_models": len({groups[c][0]["model"] for c in complete}),
              "raw_reward_complete_configurations": len(raw_complete)}
    audit = {"audit_date": "2026-10-12", "status": "data audit complete; no FAQ or model inference run",
             "benchmark_version": "DeepSWE v1.1", "leaderboard_generated_at": leaderboard["generated_at"],
             "counts": counts, "official_leaderboard_matches": len(summaries),
             "sources": inputs, "extractor_sha256": sha256(__file__),
             "official_score_contract": leaderboard["unit"],
             "declared_score_rule": "included_in_score=true and explicit outcome pass/fail =>1/0; excluded_error stays missing; no implicit missing-to-zero",
             "matrix_target": "Equal-task mean of four fixed recorded scored outcomes; no true-probability claim",
             "attempt_ordinal": "Within each task/config sorted by started_at then trial_name; not shared run identities. Source run_attempt preserved separately when present.",
             "caveats": ["No Muse Wonder or Wonder Full in this September snapshot.",
                         "Configuration combines model and reasoning effort; multiple efforts are not independent historical models.",
                         "Future validation should leave all efforts of the target model out of historical fitting.",
                         "Complete cohort selection uses all observed outcome availability; conditional retrospective population, not prospective deployment.",
                         "Five GPT-6 Astra effort configurations use verified_openai_handoff; others use trial_summary.",
                         "All70 observed-task means weight tasks equally; published attempt-pooled rates can differ when attempts per task are unequal.",
                         "Cost values are publisher estimates and may be repriced; not invoices or measured savings.",
                         "113 tasks give more historical models and repeated attempts, not a larger task population.",
                         "Source says after fairness filtering; omitted upstream trials cannot be reconstructed here."],
             "output_files": {p.name: {"bytes": p.stat().st_size, "sha256": sha256(p)} for p in sorted(output.iterdir())}}
    (output / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    return audit


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", type=Path, default=Path("research/cache/muse-wonder-audit-2026-10-12"))
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    paths = [(a.cache / "deepswe-trials-v1-1.json", TRIALS_SHA256, TRIALS_URL),
             (a.cache / "deepswe-leaderboard-v1-1.json", LEADERBOARD_SHA256, LEADERBOARD_URL)]
    for path, expected, _ in paths:
        if sha256(path) != expected:
            raise ValueError(f"Pinned source hash mismatch: {path}")
    tree_path = a.cache / "deepswe-tree.txt"
    tree = json.loads(tree_path.read_text())
    if tree["sha"] != "0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea":
        raise ValueError("Unexpected task inventory revision")
    inputs = [{"url": url, "sha256": expected, "bytes": path.stat().st_size} for path, expected, url in paths]
    inputs.append({"url": "https://api.github.com/repos/datacurve-ai/deep-swe/git/trees/" + tree["sha"] + "?recursive=1",
                   "revision": tree["sha"], "sha256": sha256(tree_path), "bytes": tree_path.stat().st_size})
    audit = write_outputs(a.output, json.loads(paths[0][0].read_text())["rows"],
                          json.loads(paths[1][0].read_text()), tree, inputs)
    print(json.dumps(audit["counts"], indent=2))


if __name__ == "__main__":
    main()
