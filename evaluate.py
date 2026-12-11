"""Run a history-assisted Harbor evaluation on a temporary Google Compute Engine VM."""

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
from pathlib import Path

import numpy as np
from dotenv import dotenv_values

from evaluation.gcp import run_vm

ROOT = Path(__file__).resolve().parent
BENCHMARKS = json.loads((ROOT / "evaluation/benchmarks.json").read_text())


def select_history(path, benchmark, model):
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or []
        if fields[:2] != ["benchmark", "task"] or len(set(fields)) != len(fields):
            raise ValueError("History needs benchmark,task followed by unique model columns")
        rows = [row for row in reader if row["benchmark"] == benchmark]
    if not rows:
        raise ValueError(f"No history for {benchmark}")
    tasks = [row["task"] for row in rows]
    if len(tasks) != len(set(tasks)) or any(
        not re.fullmatch(r"[\w.-]+", t) or t in {".", ".."} for t in tasks
    ):
        raise ValueError("Expected unique benchmark task IDs without paths")
    models = [
        name for name in fields[2:] if name.partition("@")[0] != model and any(row[name] for row in rows)
    ]
    if not models:
        raise ValueError("No history models remain after excluding the target")
    scores = np.array([[float(row[name]) for row in rows] for name in models])
    if not np.all(np.isfinite(scores) & (scores >= 0) & (scores <= 1)):
        raise ValueError("Expected finite history rewards between 0 and 1")
    return {"tasks": tasks, "models": models, "scores": scores.tolist()}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--benchmark", choices=BENCHMARKS, required=True)
    ap.add_argument(
        "--model", required=True, help="OpenRouter model ID, e.g. openrouter/openai/gpt-oss-20b"
    )
    ap.add_argument(
        "--tasks", type=int, required=True, help="Maximum number of distinct tasks to evaluate"
    )
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--history", type=Path, default=ROOT / "data/harbor-history.csv")
    ap.add_argument("--project", help="GCP project (or set GCP_PROJECT in .env)")
    ap.add_argument("--zone", default="us-central1-a")
    ap.add_argument("--vm-hours", type=int, default=1, help="Maximum VM lifetime in hours (default 1)")
    ap.add_argument("--env-file", type=Path, default=ROOT / ".env")
    args = ap.parse_args()
    if not re.fullmatch(r"openrouter/[\w.-]+/[\w.:-]+", args.model):
        ap.error("Use openrouter/<provider>/<model>")
    try:
        history = select_history(args.history, args.benchmark, args.model)
    except (OSError, ValueError, TypeError) as error:
        ap.error(str(error))
    if (
        not 1 <= args.tasks <= len(history["tasks"])
        or min(args.vm_hours, args.batch_size) < 1
        or args.seed < 0
    ):
        ap.error(
            "Use a positive task budget within the bank, positive batch size and VM hours, and a nonnegative seed"
        )
    env = {**dotenv_values(args.env_file), **os.environ}
    project = args.project or env.get("GCP_PROJECT")
    if not project or not env.get("OPENROUTER_API_KEY") or not shutil.which("gcloud"):
        ap.error(
            "Install and authenticate gcloud, then set GCP_PROJECT and OPENROUTER_API_KEY (see .env.example)"
        )
    config = dict(
        benchmark=args.benchmark,
        model=args.model,
        tasks=args.tasks,
        batch_size=args.batch_size,
        seed=args.seed,
        history_sha256=hashlib.sha256(args.history.read_bytes()).hexdigest(),
        history_models=history["models"],
        dataset=BENCHMARKS[args.benchmark],
    )
    run_vm(ROOT, config, history, project, args.zone, args.vm_hours, env["OPENROUTER_API_KEY"])


if __name__ == "__main__":
    main()
