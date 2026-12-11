"""Evaluate successive batches on the VM and save a checkpoint after each graded batch."""

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

from adaptive_belief import AdaptiveRun


def job_config(config, names):
    dataset = config["dataset"]
    job = {
        "agents": [{"name": "terminus-2", "model_name": config["model"]}],
        "n_concurrent_trials": len(names),
        "n_attempts": 1,
        "retry": {"max_retries": 0},
        **dataset.get("settings", {}),
    }
    if "git_url" in dataset:
        job["tasks"] = [
            {
                "git_url": dataset["git_url"],
                "git_commit_id": dataset["commit"],
                "path": f"{dataset['directory']}/{name}",
            }
            for name in names
        ]
    else:
        job["datasets"] = [
            {
                "name": dataset["dataset"],
                "ref": dataset["ref"],
                "task_names": [dataset["prefix"] + name for name in names],
            }
        ]
    return job


def main():
    config = json.loads(Path("config.json").read_text())
    history = json.loads(Path("history.json").read_text())
    run = AdaptiveRun.v3(np.array(history["scores"]), lam=0.3)
    tasks = history["tasks"]
    output = Path("results")
    output.mkdir(exist_ok=True)
    os.environ["OPENROUTER_API_KEY"] = Path("openrouter.key").read_text().strip()
    for batch, start in enumerate(range(0, config["tasks"], config["batch_size"])):
        size = min(config["batch_size"], config["tasks"] - start)
        plan = run.plan_batch(size, np.random.default_rng([config["seed"], batch]))
        names = [tasks[draw["task"]] for draw in plan]
        job = f"batch-{batch:03d}"
        path = output / f"{job}.json"
        path.write_text(json.dumps(job_config(config, names), indent=2))
        print(f"{job}: {', '.join(names)}", flush=True)
        status = subprocess.run(["harbor", "run", "-c", str(path), "-o", str(output), "--job-name", job])
        trials = {}
        for record in (output / job).glob("*/result.json"):
            trial = json.loads(record.read_text())
            name = trial["task_name"].split("/")[-1]
            exception = (trial.get("exception_info") or {}).get("exception_type")
            rewards = (trial.get("verifier_result") or {}).get("rewards") or {}
            reward = rewards.get("reward", next(iter(rewards.values()), None))
            if exception not in (None, "AgentTimeoutError") or reward is None or name in trials:
                sys.exit(f"{job}/{name}: ungraded or duplicate trial ({exception}); inspect {record}")
            trials[name] = {
                "reward": reward,
                "exception": exception,
                "cost_usd": (trial.get("agent_result") or {}).get("cost_usd"),
            }
        if status.returncode or set(trials) != set(names):
            sys.exit(f"{job}: Harbor exited {status.returncode}; expected {names}, got {list(trials)}")
        run.record(plan, {draw["task"]: trials[name]["reward"] for draw, name in zip(plan, names)})
        score, width = run.estimate()
        checkpoint = {
            "n": len(run.observed),
            "tasks": names,
            "trials": trials,
            "draws": plan,
            "estimate": score,
            "half_width": width if np.isfinite(width) else None,
        }
        with (output / "checkpoints.jsonl").open("a") as stream:
            print(json.dumps(checkpoint, allow_nan=False), file=stream)
        print(
            f"{len(run.observed)} tasks graded. Rewards: {[trials[t]['reward'] for t in names]}",
            flush=True,
        )
        if np.isfinite(width):
            print(f"Estimated full score: {score:.1%} ± {100 * width:.1f} percentage points", flush=True)


if __name__ == "__main__":
    main()
