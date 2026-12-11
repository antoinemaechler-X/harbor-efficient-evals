"""Reproduce the ±5 percentage point stopping checkpoint for Nemotron GPQA run 1."""
import argparse
import csv
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/single-run-history-estimator"))
from adaptive_belief import AdaptiveRun
from history_belief import build_belief, estimate

REPLAYS = 300
TARGET = 0.05
BATCH = 8


def read_gpqa_history():
    with (ROOT / "data/harbor-history.csv").open(newline="") as stream:
        reader = csv.DictReader(stream)
        models = reader.fieldnames[2:]
        rows = [row for row in reader if row["benchmark"] == "gpqa-diamond"]
    tasks = [row["task"] for row in rows]
    if len(tasks) != len(set(tasks)):
        raise ValueError("Duplicate GPQA task in history")
    history = np.array([[float(row[model]) for row in rows] for model in models])
    return tasks, history


def read_outcomes(tasks):
    with (ROOT / "data/nemotron-gpqa-run1.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    scores = {row["task"]: float(row["reward"]) for row in rows}
    if len(rows) != len(scores) or set(scores) != set(tasks):
        raise ValueError("Expected one Nemotron outcome per GPQA history task")
    return np.array([scores[task] for task in tasks])


def random_stops(history, outcomes, orders, method):
    belief = build_belief(history)
    total = len(outcomes)
    stops = np.full(REPLAYS, total)
    covered = np.ones(REPLAYS, dtype=bool)
    for n in range(2 * BATCH, total, BATCH):
        indices = orders[:, :n]
        means, widths, _ = estimate(belief, indices, outcomes[indices], method)
        first = (stops == total) & (widths <= TARGET)
        stops[first] = n
        covered[first] = np.abs(means[first] - outcomes.mean()) <= widths[first]
    return stops.mean(), covered.mean()


def adaptive_stops(history, outcomes, rng):
    total = len(outcomes)
    truth = outcomes.mean()
    stops, covered = [], []
    for _ in range(REPLAYS):
        run = AdaptiveRun.v3(history, lam=0.3)
        stop, covers = total, True
        # Consume each full trajectory to preserve the study's random-number sequence.
        while len(run.observed) < total:
            batch = run.plan_batch(BATCH, rng)
            run.record(batch, {d["task"]: outcomes[d["task"]] for d in batch})
            n = len(run.observed)
            if stop == total and 2 * BATCH <= n < total:
                mean, width = run.estimate()
                if width <= TARGET:
                    stop, covers = n, abs(mean - truth) <= width
        stops.append(stop)
        covered.append(covers)
    return np.mean(stops), np.mean(covered)


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog="Use ./reproduce --live for one paid Harbor task.")
    parser.parse_args()
    tasks, history = read_gpqa_history()
    outcomes = read_outcomes(tasks)
    # Original run index 5 in the November 18 stopping-curve study.
    rng = np.random.default_rng([20261118, 5])
    orders = np.array([rng.permutation(len(tasks)) for _ in range(REPLAYS)])
    print(f"GPQA Diamond · Nemotron run 1 · {len(tasks)} tasks · {REPLAYS} replays per method")
    print(f"Full score: {outcomes.sum():g}/{len(tasks)} ({outcomes.mean():.1%})")
    print("First interval within ±5 percentage points")
    print(f"{'Method':<28}{'Mean tasks':>12}{'Coverage':>12}")
    for label, (tasks_used, coverage) in [
        ("Adaptive + history", adaptive_stops(history, outcomes, rng)),
        ("Random + history", random_stops(history, outcomes, orders, "reg_shrunk")),
        ("Plain random", random_stops(history, outcomes, orders, "plain")),
    ]:
        print(f"{label:<28}{tasks_used:>12.1f}{coverage:>12.1%}")


if __name__ == "__main__":
    main()
