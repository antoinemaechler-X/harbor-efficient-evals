"""Exact finite-bank planning and explicit stochastic-attempt calculations.

No agent calls, no prices, no asymptotic coverage claims. The exact interval
comes from the repository's already-tested hypergeometric inversion baseline.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
import platform
import statistics
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/statistical-audits"))
from exact_binary_audit import hypergeometric_interval


def mean_variance(values):
    return statistics.variance(values) if len(values) > 1 else 0.0


def stochastic_score_variance(probabilities, predictions, sampled, repeats=1):
    """Variance of m_bar + sample mean(Y_bar - m), under SRSWOR tasks.

    Each selected task receives `repeats` independent Bernoulli attempts.
    Predictor is fixed before target outcomes. The target is mean(probabilities).
    Assumes independence between tasks, attempts, and task sampling.
    """
    N = len(probabilities)
    if not N or N != len(predictions) or not 1 <= sampled <= N or repeats < 1:
        raise ValueError("Invalid population, sample size, or repeats.")
    if not isinstance(sampled, int) or not isinstance(repeats, int):
        raise ValueError("Sample size and repeats must be integers.")
    if any(not 0 <= p <= 1 for p in probabilities):
        raise ValueError("Bernoulli probabilities must be in [0, 1].")
    if any(not math.isfinite(m) for m in predictions):
        raise ValueError("Predictions must be finite.")
    residual = [p - m for p, m in zip(probabilities, predictions)]
    task_component = (1 - sampled / N) * mean_variance(residual) / sampled
    noise_component = statistics.mean(p * (1 - p) for p in probabilities) / (sampled * repeats)
    return task_component, noise_component


def miss_all_changes(population, changed, sampled):
    """SRSWOR probability of seeing none of a specified changed subset."""
    if not 0 <= changed <= population or not 0 <= sampled <= population:
        raise ValueError("Counts must be within the population.")
    if sampled > population - changed:
        return 0.0
    return math.comb(population - changed, sampled) / math.comb(population, sampled)


def complete_cohort_example():
    """Exact counterexample: fast failures and slow successes, six fixed jobs."""
    labels = [0, 0, 0, 1, 1, 1]
    times = [1, 2, 3, 4, 5, 6]
    whole, first_two = [], []
    for selected in itertools.combinations(range(6), 3):
        whole.append(statistics.mean(labels[i] for i in selected))
        completed = sorted(selected, key=lambda i: times[i])[:2]
        first_two.append(statistics.mean(labels[i] for i in completed))
    return {
        "labels": labels, "durations_synthetic_units": times,
        "population_score": statistics.mean(labels),
        "assigned": 3, "first_completed": 2, "equally_likely_subsets": len(whole),
        "complete_cohort_mean": statistics.mean(whole),
        "first_two_completed_mean": statistics.mean(first_two),
        "first_two_completed_bias": statistics.mean(first_two) - statistics.mean(labels),
        "interpretation": "Synthetic exact enumeration, not measured Harbor latency.",
    }


def interval_profile(N, n, alpha=.05):
    """All possible observed k: worst width and mean width at central true K."""
    intervals = [hypergeometric_interval(N, n, k, alpha) for k in range(n + 1)]
    widths = [(hi - lo) / N for lo, hi in intervals]
    K = N // 2
    denominator = math.comb(N, n)
    support = range(max(0, n - N + K), min(n, K) + 1)
    masses = [(k, math.comb(K, k) * math.comb(N - K, n - k) / denominator) for k in support]
    return {
        "N": N, "n": n, "fraction": n / N, "alpha": alpha,
        "worst_full_width": max(widths),
        "central_K": K,
        "mean_full_width_at_central_K": sum(mass * widths[k] for k, mass in masses),
        "coverage_at_central_K": sum(mass for k, mass in masses if intervals[k][0] <= K <= intervals[k][1]),
    }


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    # Refuse to overwrite completed evidence; use another --output directory.
    if any(output.iterdir()):
        raise FileExistsError(f"Output directory must be empty: {output}")
    profiles = [interval_profile(N, n) for N in (89, 100) for n in range(1, N + 1)]
    profiles += [interval_profile(500, n) for n in (25, 50, 100, 200, 350, 450, 500)]
    write_csv(output / "exact_interval_profiles.csv", profiles)
    thresholds = []
    for N in (89, 100):
        subset = [row for row in profiles if row["N"] == N]
        for full_width in (.2, .1, .05):
            first = next(row for row in subset if row["worst_full_width"] <= full_width + 1e-12)
            thresholds.append({"N": N, "target_full_width": full_width,
                               "minimum_n_for_every_observed_k": first["n"],
                               "actual_worst_full_width": first["worst_full_width"]})
    write_csv(output / "precision_thresholds.csv", thresholds)

    changes = []
    for N in (89, 100, 500):
        for changed in (1, max(1, round(.05 * N)), max(1, round(.1 * N))):
            minimum = next(n for n in range(N + 1) if miss_all_changes(N, changed, n) <= .05)
            changes.append({"N": N, "changed_tasks": changed, "changed_fraction": changed / N,
                            "n_for_95pct_chance_observe_at_least_one": minimum,
                            "miss_probability_at_20pct_sample": miss_all_changes(N, changed, int(.2 * N))})
    write_csv(output / "change_detection.csv", changes)

    stochastic = []
    for N in (89, 100, 500):
        scenarios = {
            "all_p_half": [0.5] * N,
            "strong_task_heterogeneity": [0.1 if i < N // 2 else 0.9 for i in range(N)],
        }
        for name, probabilities in scenarios.items():
            for predictor_name, predictions in (("constant_half", [0.5] * N), ("oracle_p", probabilities)):
                for sampled in sorted(set((max(1, N // 4), N // 2, N))):
                    for repeats in (1, 3, 5):
                        a, b = stochastic_score_variance(probabilities, predictions, sampled, repeats)
                        stochastic.append({"N": N, "scenario": name, "predictor": predictor_name,
                                           "tasks": sampled, "repeats": repeats, "attempts": sampled * repeats,
                                           "task_sampling_variance": a, "attempt_noise_variance": b,
                                           "total_standard_error": math.sqrt(a + b),
                                           "normal_reference_half_width_not_a_guarantee": 1.96 * math.sqrt(a + b)})
    write_csv(output / "stochastic_noise.csv", stochastic)
    (output / "completion_order.json").write_text(json.dumps(complete_cohort_example(), indent=2) + "\n")
    input_paths = [Path(__file__), ROOT / "experiments/statistical-audits/exact_binary_audit.py"]
    manifest = {
        "date_local": "2026-10-11", "date_utc": "2026-10-12", "python": platform.python_version(),
        "method": "Exact combinatorial enumeration and algebra; no Monte Carlo seed needed.",
        "models": "Synthetic Bernoulli probabilities only; no model execution.",
        "cost": {"paid_inference_calls": 0, "cloud_jobs": 0},
        "inputs": [{"path": str(p.relative_to(ROOT)), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in input_paths],
        "sources": ["https://arxiv.org/abs/2006.04347v4"],
        "source_scope": "Background on finite-population vs sequential inference; calculations here are local derivations.",
        "notes": ["Exact interval target is the realized fixed binary bank, not stochastic expected performance.",
                  "Width threshold is a fixed-n planning property of the specified equal-tailed interval, not a lower bound over all designs.",
                  "Change detection means observing a member of a specified changed subset, not a general regression significance test.",
                  "Normal reference widths in stochastic_noise.csv are scale illustrations, not guaranteed confidence intervals."],
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"precision_thresholds": thresholds, "completion_order": complete_cohort_example()}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "results/2026-10-11")
    run(parser.parse_args().output)
