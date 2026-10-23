"""Collect Harbor trial results into a summary and one task table per benchmark.

Reads results/jobs/<job>/<trial>/result.json and writes:
  results/trials.csv                  one row per trial
  results/summary.csv                 one row per benchmark and model
  results/benchmarks/<dataset>.csv    task x model reward

A trial is scored when the verifier produced a reward and the only exception,
if any, was the agent timing out (Harbor still grades those). Any other
exception, such as a rate-limit error, marks the trial as an error: it stays in
trials.csv but is left out of the tables, so it never counts as a failure.
A timed-out trial is replaced when the same task and model has a scored attempt
with a longer agent time limit (--agent-timeout-multiplier): it stays in
trials.csv with status "replaced" and is left out of the tables.
In the tables a task with no scored attempt counts as 0, and models in EXCLUDED
(the oracle's reference solutions) are left out.
"""
from __future__ import annotations

import csv
import json
import shutil
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
GRADED_EXCEPTIONS = {None, "AgentTimeoutError"}
EXCLUDED = {"oracle"}
FIELDS = [
    "dataset", "dataset_ref", "task", "model", "attempt", "status", "reward",
    "exception", "agent", "agent_version", "llm", "effort", "input_tokens",
    "cache_tokens", "output_tokens", "cost_usd", "duration_s", "started_at",
    "job", "trial", "task_checksum", "timeout_multiplier",
]
SUMMARY_FIELDS = ["benchmark", "model", "score", "passed", "tasks", "unscored_as_zero", "cost_usd"]


def model_label(agent, llm, effort):
    """Table column name: the model, plus effort and a non-default agent."""
    label = llm or agent
    if effort:
        label += f"@{effort}"
    if llm and agent != "terminus-2":
        label = f"{agent}:{label}"
    return label


def read_trial(path, job_config):
    data = json.loads(path.read_text())
    agent = data["config"]["agent"]
    effort = (agent.get("kwargs") or {}).get("reasoning_effort")
    rewards = (data.get("verifier_result") or {}).get("rewards") or {}
    reward = rewards.get("reward", next(iter(rewards.values()), None))
    exception = (data.get("exception_info") or {}).get("exception_type")
    usage = data.get("agent_result") or {}
    started, finished = data.get("started_at"), data.get("finished_at")
    datasets = job_config.get("datasets") or [{}]
    dataset = data.get("source") or datasets[0].get("name") or "adhoc"
    match = next((d for d in datasets if d.get("name") == dataset), datasets[0])
    return {
        "dataset": dataset,
        "dataset_ref": match.get("ref") or match.get("version"),
        "task": data["task_name"].split("/")[-1],
        "model": model_label(agent.get("name"), agent.get("model_name"), effort),
        "status": "scored" if reward is not None and exception in GRADED_EXCEPTIONS else "error",
        "reward": reward,
        "exception": exception,
        "agent": agent.get("name"),
        "agent_version": (data.get("agent_info") or {}).get("version"),
        "llm": agent.get("model_name"),
        "effort": effort,
        "input_tokens": usage.get("n_input_tokens"),
        "cache_tokens": usage.get("n_cache_tokens"),
        "output_tokens": usage.get("n_output_tokens"),
        "cost_usd": usage.get("cost_usd"),
        "duration_s": round((datetime.fromisoformat(finished) - datetime.fromisoformat(started)).total_seconds(), 1)
        if started and finished else None,
        "started_at": started,
        "job": path.parent.parent.name,
        "trial": path.parent.name,
        "task_checksum": data.get("task_checksum"),
        "timeout_multiplier": data["config"].get("agent_timeout_multiplier")
        or data["config"].get("timeout_multiplier") or 1.0,
    }


def write_tables(rows, out_dir):
    table_dir = out_dir / "benchmarks"
    # Rebuilt from scratch so a benchmark whose jobs were moved away leaves no stale table.
    shutil.rmtree(table_dir, ignore_errors=True)
    table_dir.mkdir(parents=True)
    kept = [r for r in rows if r["model"] not in EXCLUDED]
    summary = []
    for dataset in sorted({r["dataset"] for r in kept}):
        subset = [r for r in kept if r["dataset"] == dataset]
        checksums = defaultdict(set)
        for r in subset:
            checksums[r["task"]].add(r["task_checksum"])
        for task, seen in checksums.items():
            if len(seen) > 1:
                print(f"warning: {dataset}/{task} mixes {len(seen)} task versions", file=sys.stderr)
        tasks = sorted({r["task"] for r in subset})
        models = sorted({r["model"] for r in subset})
        reward, cost = {}, defaultdict(float)
        for r in subset:
            cost[r["model"]] += float(r["cost_usd"] or 0)
            if r["status"] == "scored":
                reward[r["task"], r["model"]] = float(r["reward"])
        with (table_dir / f"{dataset.replace('/', '__')}.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["task", *models])
            for t in tasks:
                writer.writerow([t, *(round(reward.get((t, m), 0.0), 4) for m in models)])
        for m in models:
            passed = sum(reward.get((t, m), 0.0) for t in tasks)
            summary.append({
                "benchmark": dataset,
                "model": m,
                "score": round(passed / len(tasks), 3),
                "passed": round(passed, 2),
                "tasks": len(tasks),
                "unscored_as_zero": sum((t, m) not in reward for t in tasks),
                "cost_usd": round(cost[m], 2),
            })
    summary.sort(key=lambda s: (s["benchmark"], -s["score"]))
    with (out_dir / "summary.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=SUMMARY_FIELDS)
        writer.writeheader()
        writer.writerows(summary)
    return summary


def collect(jobs_dir, out_dir):
    rows = []
    for path in sorted(jobs_dir.glob("*/*/result.json")):
        config_path = path.parent.parent / "config.json"
        job_config = json.loads(config_path.read_text()) if config_path.exists() else {}
        rows.append(read_trial(path, job_config))

    # Harbor names trials <task>__<random>, so number attempts by start time.
    groups = defaultdict(list)
    for row in rows:
        groups[row["dataset"], row["task"], row["model"]].append(row)
    for group in groups.values():
        for attempt, row in enumerate(sorted(group, key=lambda r: r["started_at"] or ""), 1):
            row["attempt"] = attempt
        # A timeout is replaced by a scored attempt of the same task with a longer time limit.
        longest = max((r["timeout_multiplier"] for r in group if r["status"] == "scored"), default=0)
        for row in group:
            if row["exception"] == "AgentTimeoutError" and row["timeout_multiplier"] < longest:
                row["status"] = "replaced"
    rows.sort(key=lambda r: (r["dataset"], r["task"], r["model"], r["attempt"]))

    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "trials.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    write_tables(rows, out_dir)
    return rows


def main():
    out_dir = HERE / "results"
    if not collect(HERE / "results/jobs", out_dir):
        print("No trials in results/jobs yet.")
        return
    with (out_dir / "summary.csv").open() as stream:
        for s in csv.DictReader(stream):
            print(f"{s['benchmark']}  {s['model']}: {float(s['score']):.3f}  {float(s['passed']):g}/{s['tasks']}"
                  f"  unscored as 0: {s['unscored_as_zero']}  ${float(s['cost_usd']):.2f}")


if __name__ == "__main__":
    main()
