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


def graded_trial(record, benchmark):
    trial = json.loads(record.read_text())
    name = trial["task_name"].split("/")[-1]
    exception = (trial.get("exception_info") or {}).get("exception_type")
    rewards = (trial.get("verifier_result") or {}).get("rewards") or {}
    reward = rewards.get("reward", next(iter(rewards.values()), None))
    label = exception
    if benchmark == "aider-polyglot":
        stdout = record.parent / "verifier/test-stdout.txt"
        log = stdout.read_text(errors="replace") if stdout.exists() else ""
        if name.startswith("polyglot_cpp_") and reward is None and exception == "RewardFileNotFoundError":
            if "error:" in log or "undefined reference to" in log:
                reward, label = 0, "CppBuildFailure"
        if (
            name.startswith("polyglot_java_")
            and "Downloading https://services.gradle.org" in log
            and ("SocketTimeoutException" in log or "UnknownHostException" in log)
        ):
            return name, None
    if reward is None or label not in (None, "AgentTimeoutError", "CppBuildFailure"):
        return name, None
    return name, {
        "reward": reward,
        "exception": label,
        "cost_usd": (trial.get("agent_result") or {}).get("cost_usd"),
    }


def grade_batch(config, names, job, output):
    trials = {}
    for attempt in range(3):
        pending = [name for name in names if name not in trials]
        attempt_name = job if attempt == 0 else f"{job}-retry{attempt}"
        path = output / f"{attempt_name}.json"
        path.write_text(json.dumps(job_config(config, pending), indent=2))
        status = subprocess.run(
            ["harbor", "run", "-c", str(path), "-o", str(output), "--job-name", attempt_name]
        )
        seen = set()
        for record in (output / attempt_name).glob("*/result.json"):
            name, result = graded_trial(record, config.get("benchmark"))
            if name not in pending or name in seen:
                sys.exit(f"{attempt_name}: unexpected or duplicate result for {name}")
            seen.add(name)
            if result is not None:
                trials[name] = result
        if len(trials) == len(names):
            return trials
        print(
            f"{attempt_name}: {len(names) - len(trials)} ungraded tasks; Harbor exit {status.returncode}",
            flush=True,
        )
    sys.exit(f"{job}: ungraded after three attempts: {sorted(set(names) - set(trials))}")


def main():
    config = json.loads(Path("config.json").read_text())
    history = json.loads(Path("history.json").read_text())
    run = AdaptiveRun.v3(np.array(history["scores"]), lam=0.3)
    tasks = history["tasks"]
    output = Path("results")
    output.mkdir(exist_ok=True)
    os.environ["OPENROUTER_API_KEY"] = Path("openrouter.key").read_text().strip()
    checkpoints = output / "checkpoints.jsonl"
    saved = (
        [json.loads(line) for line in checkpoints.read_text().splitlines()]
        if checkpoints.exists()
        else []
    )
    for batch, start in enumerate(range(0, config["tasks"], config["batch_size"])):
        size = min(config["batch_size"], config["tasks"] - start)
        plan = run.plan_batch(size, np.random.default_rng([config["seed"], batch]))
        names = [tasks[draw["task"]] for draw in plan]
        job = f"batch-{batch:03d}"
        if batch < len(saved):
            prior = saved[batch]
            if prior["tasks"] != names or prior["draws"] != plan or prior["n"] != start + size:
                sys.exit(f"{job}: saved checkpoint does not match this configuration")
            run.record(
                plan, {draw["task"]: prior["trials"][name]["reward"] for draw, name in zip(plan, names)}
            )
            continue
        if (output / job).exists() or (output / f"{job}.json").exists():
            sys.exit(f"{job}: found an unfinished batch; preserve and inspect its trials before resuming")
        print(f"{job}: {', '.join(names)}", flush=True)
        trials = grade_batch(config, names, job, output)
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
