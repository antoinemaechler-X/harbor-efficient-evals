"""Compare task counts at a ±5 percentage point interval using saved full-bank outcomes."""

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/single-run-history-estimator"))
sys.path.insert(0, str(ROOT))
from evaluate import BENCHMARKS, select_history
from adaptive_belief import AdaptiveRun
from history_belief import build_belief, estimate

REPLAYS = 300
TARGET = 0.05
BATCH = 8
NEMOTRON = "openrouter/nvidia/nemotron-3.5-super-vl"
REFERENCE_FILES = {
    "gpqa-diamond": ROOT / "data/nemotron-gpqa-run1.csv",
    "aider-polyglot": ROOT / "data/nemotron-polyglot-run1.csv",
}


def align_outcomes(tasks, pairs):
    rows = list(pairs)
    scores = dict(rows)
    if len(rows) != len(scores) or set(scores) != set(tasks):
        raise ValueError(
            "Expected one outcome for every history task; partial or duplicate runs cannot be replayed"
        )
    values = np.array([float(scores[t]) for t in tasks])
    if not np.all(np.isfinite(values) & (values >= 0) & (values <= 1)):
        raise ValueError("Expected finite verifier rewards between 0 and 1")
    return values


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
    return stops, covered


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
    return np.array(stops), np.array(covered)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--run", type=Path, help="Output directory from a completed VM evaluation")
    source.add_argument("--outcomes", type=Path, help="CSV with task,reward columns")
    parser.add_argument(
        "--reward-column", default="reward", help="Reward column when reading an outcome CSV"
    )
    parser.add_argument("--history", type=Path, default=ROOT / "data/harbor-history.csv")
    parser.add_argument(
        "--benchmark", choices=BENCHMARKS, help="Benchmark for an outcome CSV (default gpqa-diamond)"
    )
    parser.add_argument("--model", help="Target model for an outcome CSV (default Nemotron 3.5 Super VL)")
    parser.add_argument(
        "--stream", type=int, help="November 18 replay stream (defaults: GPQA 5, Polyglot 18, other 0)"
    )
    args = parser.parse_args()
    benchmark = args.benchmark or "gpqa-diamond"
    model = args.model or NEMOTRON
    if args.run:
        if args.benchmark or args.model:
            parser.error("--run reads the benchmark and model from its saved configuration")
        config = json.loads((args.run / "config.json").read_text())
        if hashlib.sha256(args.history.read_bytes()).hexdigest() != config["history_sha256"]:
            parser.error("--history must match the matrix recorded in the VM run")
        benchmark, model = config["benchmark"], config["model"]
        batches = [
            json.loads(line) for line in (args.run / "results/checkpoints.jsonl").read_text().splitlines()
        ]
        pairs = [(task, v["reward"]) for batch in batches for task, v in batch["trials"].items()]
    else:
        path = args.outcomes
        if path is None:
            if benchmark not in REFERENCE_FILES or model != NEMOTRON:
                parser.error("Provide --outcomes for this benchmark and model, or use --run")
            path = REFERENCE_FILES[benchmark]
        with path.open(newline="") as stream:
            pairs = [(row["task"], row[args.reward_column]) for row in csv.DictReader(stream)]
    bank = select_history(args.history, benchmark, model)
    tasks, history = bank["tasks"], np.array(bank["scores"])
    outcomes = align_outcomes(tasks, pairs)
    stream_id = (
        args.stream
        if args.stream is not None
        else {"gpqa-diamond": 5, "aider-polyglot": 18}.get(benchmark, 0)
    )
    rng = np.random.default_rng([20261118, stream_id])
    orders = np.array([rng.permutation(len(tasks)) for _ in range(REPLAYS)])
    print(
        f"{benchmark} · {model} · {len(tasks)} tasks · {REPLAYS} replays per method (stream {stream_id})"
    )
    print(f"Full score: {outcomes.sum():g}/{len(tasks)} ({outcomes.mean():.1%})")
    print("First interval within ±5 percentage points")
    print(f"{'Method':<28}{'Mean tasks':>12}{'Coverage':>12}")
    methods = [
        ("Adaptive + history", adaptive_stops(history, outcomes, rng)),
        ("Random + history", random_stops(history, outcomes, orders, "reg_shrunk")),
        ("Plain random", random_stops(history, outcomes, orders, "plain")),
    ]
    for label, (stops, covered) in methods:
        print(f"{label:<28}{stops.mean():>12.1f}{covered.mean():>12.1%}")

    adaptive, plain = methods[0][1][0], methods[2][1][0]
    difference = plain.mean() - adaptive.mean()
    direction = "fewer" if difference >= 0 else "more"
    print(
        f"Adaptive + history used {abs(difference):.1f} {direction} tasks than plain random "
        f"({abs(difference) / plain.mean():.1%} {direction}, mean across replays)."
    )
    if np.all(plain == plain[0]):
        print(f"Plain random stopped at {plain[0]:g} tasks in all {len(plain)} replays.")
        return
    low, high = np.quantile(plain, [0.1, 0.9], method="inverted_cdf")
    print(
        f"Plain random stopping counts: 10th percentile {low:g}, median {np.median(plain):g}, "
        f"90th percentile {high:g}."
    )


if __name__ == "__main__":
    main()
