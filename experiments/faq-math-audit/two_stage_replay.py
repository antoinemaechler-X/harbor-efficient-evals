"""Honest pilot slope tuning followed by a parallel finite-bank residual audit.

Retrospective labels only. Historical predictors exclude the target model.
The sampled pilot is included exactly; only the remaining tasks are imputed
and corrected. No target-dependent tuning is applied retroactively to pilot
corrections. This is a classical model-assisted sampling design, not new FAQ.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import itertools
import json
import math
from pathlib import Path
import platform
import time

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def clipped_slope(y, f):
    centered_f = f - np.mean(f, axis=-1, keepdims=True)
    centered_y = y - np.mean(y, axis=-1, keepdims=True)
    numerator = np.sum(centered_y * centered_f, axis=-1)
    denominator = np.sum(centered_f ** 2, axis=-1)
    ratio = np.divide(numerator, denominator, out=np.zeros_like(numerator, dtype=float), where=denominator > 1e-15)
    return np.clip(ratio, 0, 1)


def frozen_history(history):
    """Nested leave-one-historical-model tuning, with target row excluded."""
    f = history.mean(axis=0)
    pseudo = (history.sum(axis=0)[None, :] - history) / (len(history) - 1)
    fp = pseudo - pseudo.mean(axis=1, keepdims=True)
    yh = history - history.mean(axis=1, keepdims=True)
    denominator = np.sum(fp ** 2)
    slope = float(np.clip(np.sum(fp * yh) / denominator, 0, 1)) if denominator else 0.
    return f, slope


def exact_tiny_bank_check():
    y, f = np.array([1., 0., 1., 0., 0., 1.]), np.array([.1, .2, .6, .8, .3, .9])
    n, pilot_size, residual_size = len(y), 2, 2
    all_values, conditional_variances, mean_sample_variances, slopes = [], [], [], []
    recycled_values, recycled_variances = [], []
    max_conditional_bias = 0.
    for pilot in itertools.combinations(range(n), pilot_size):
        pilot = np.array(pilot)
        remainder = np.array([i for i in range(n) if i not in pilot])
        slope = float(clipped_slope(y[pilot], f[pilot]))
        values, variances = [], []
        for sample in itertools.combinations(remainder, residual_size):
            sample = np.array(sample)
            observed = y[sample] - slope * f[sample]
            estimate = (y[pilot].sum() + slope * f[remainder].sum() + len(remainder) * observed.mean()) / n
            estimated_variance = (len(remainder) / n) ** 2 * (1 - residual_size / len(remainder)) * observed.var(ddof=1) / residual_size
            values.append(estimate)
            variances.append(estimated_variance)
            fixed_slope = .7
            pilot_estimate = f.mean() * fixed_slope + (y[pilot] - fixed_slope * f[pilot]).mean()
            pilot_variance = (1 - pilot_size / n) * (y[pilot] - fixed_slope * f[pilot]).var(ddof=1) / pilot_size
            total = pilot_size + residual_size
            weight = pilot_size * (n - total) / (total * (n - pilot_size))
            recycled_values.append(weight * pilot_estimate + (1 - weight) * estimate)
            recycled_variances.append(weight ** 2 * pilot_variance + (1 - weight) ** 2 * estimated_variance)
        conditional_variance = (len(remainder) / n) ** 2 * (1 - residual_size / len(remainder)) * (y[remainder] - slope * f[remainder]).var(ddof=1) / residual_size
        max_conditional_bias = max(max_conditional_bias, abs(np.mean(values) - y.mean()))
        assert abs(np.mean(values) - y.mean()) < 1e-12
        assert math.isclose(np.var(values), conditional_variance, abs_tol=1e-12)
        assert math.isclose(np.mean(variances), conditional_variance, abs_tol=1e-12)
        all_values.extend(values)
        conditional_variances.append(conditional_variance)
        mean_sample_variances.append(np.mean(variances))
        slopes.append(slope)
    assert math.isclose(np.var(all_values), np.mean(conditional_variances), abs_tol=1e-12)
    assert math.isclose(np.mean(recycled_values), y.mean(), abs_tol=1e-12)
    assert math.isclose(np.mean(recycled_variances), np.var(recycled_values), abs_tol=1e-12)
    return dict(labels=y.tolist(), predictions=f.tolist(), pilot_size=pilot_size, residual_size=residual_size,
                enumerated_designs=len(all_values), target=float(y.mean()), expectation=float(np.mean(all_values)),
                maximum_conditional_bias=max_conditional_bias, actual_variance=float(np.var(all_values)),
                mean_conditional_variance=float(np.mean(conditional_variances)),
                mean_estimated_variance=float(np.mean(mean_sample_variances)),
                pilot_slopes=slopes, recycled_expectation=float(np.mean(recycled_values)),
                recycled_actual_variance=float(np.var(recycled_values)),
                recycled_mean_estimated_variance=float(np.mean(recycled_variances)))


def bank(path):
    with path.open() as handle:
        rows = list(csv.reader(handle))
    return rows[0][1:], [row[0] for row in rows[1:]], np.array([[float(v) for v in row[1:]] for row in rows[1:]]).T


def replay_model(y, f, historical_slope, costs, permutations, target):
    n, reps, budget = len(y), len(permutations), 100
    selected = permutations[:, :budget]
    observed_cost = costs[selected].sum(axis=1)
    yp, fp = y[permutations], f[permutations]
    rows = []
    baseline_residual = y - historical_slope * f
    baseline_variance = (1 - budget / n) * baseline_residual.var(ddof=1) / budget
    for pilot_size in (0, 10, 25, 50):
        remaining, m = n - pilot_size, budget - pilot_size
        pilot_y, pilot_f = yp[:, :pilot_size], fp[:, :pilot_size]
        sampled_y, sampled_f = yp[:, pilot_size:budget], fp[:, pilot_size:budget]
        modes = ["classical", "historical_slope"] + (["pilot_slope", "pilot_slope_recycled"] if pilot_size else [])
        for mode in modes:
            if mode == "classical": slopes = np.zeros(reps)
            elif mode == "historical_slope": slopes = np.full(reps, historical_slope)
            else: slopes = clipped_slope(pilot_y, pilot_f)
            # All target-dependent learning occurs in the pilot. The remainder
            # sample was randomized independently conditional on this pilot.
            sum_pilot_y = pilot_y.sum(axis=1)
            sum_remaining_f = f.sum() - pilot_f.sum(axis=1)
            residuals = sampled_y - slopes[:, None] * sampled_f
            estimates = (sum_pilot_y + slopes * sum_remaining_f + remaining * residuals.mean(axis=1)) / n
            variance_estimates = (remaining / n) ** 2 * (1 - m / remaining) * residuals.var(axis=1, ddof=1) / m
            # Full labels enter only these POST-DESIGN oracle diagnostics.
            sum_remaining_y = y.sum() - sum_pilot_y
            sum_remaining_yf = (y * f).sum() - (pilot_y * pilot_f).sum(axis=1)
            sum_remaining_f2 = (f ** 2).sum() - (pilot_f ** 2).sum(axis=1)
            remaining_e2_sum = sum_remaining_y - 2 * slopes * sum_remaining_yf + slopes ** 2 * sum_remaining_f2
            remaining_e_sum = sum_remaining_y - slopes * sum_remaining_f
            residual_population_variance = (remaining_e2_sum - remaining_e_sum ** 2 / remaining) / (remaining - 1)
            conditional_variance = (remaining / n) ** 2 * (1 - m / remaining) * np.maximum(0, residual_population_variance) / m
            recycling_weight = 0.
            variance_semantics = "Mean of exact conditional variances; conditional expectation is the fixed target."
            if mode == "pilot_slope_recycled":
                recycling_weight = pilot_size * (n - budget) / (budget * remaining)
                pilot_residuals = pilot_y - historical_slope * pilot_f
                pilot_estimates = historical_slope * f.mean() + pilot_residuals.mean(axis=1)
                pilot_variance_estimates = (1 - pilot_size / n) * pilot_residuals.var(axis=1, ddof=1) / pilot_size
                pilot_exact_variance = (1 - pilot_size / n) * baseline_residual.var(ddof=1) / pilot_size
                estimates = recycling_weight * pilot_estimates + (1 - recycling_weight) * estimates
                variance_estimates = recycling_weight ** 2 * pilot_variance_estimates + (1 - recycling_weight) ** 2 * variance_estimates
                conditional_variance = recycling_weight ** 2 * pilot_exact_variance + (1 - recycling_weight) ** 2 * conditional_variance
                variance_semantics = "w^2*Var(pilot estimator)+(1-w)^2*E Var(remainder|pilot); covariance is zero by conditional mean."
                # Same frozen slope must recover the ordinary all-100 SRS
                # corrected estimator pointwise, not merely in expectation.
                frozen_remainder = (sum_pilot_y + historical_slope * sum_remaining_f
                                    + remaining * (sampled_y - historical_slope * sampled_f).mean(axis=1)) / n
                reconstructed = recycling_weight * pilot_estimates + (1 - recycling_weight) * frozen_remainder
                full_srs = historical_slope * f.mean() + (yp[:, :budget] - historical_slope * fp[:, :budget]).mean(axis=1)
                np.testing.assert_allclose(reconstructed, full_srs, atol=1e-12)
            errors = estimates - y.mean()
            widths = 1.959963984540054 * np.sqrt(variance_estimates)
            rows.append(dict(target=target, population=n, total_labels=budget, pilot_labels=pilot_size,
                             residual_labels=m, mode=mode, repetitions=reps, target_score=float(y.mean()),
                             historical_slope=historical_slope, mean_slope=float(slopes.mean()),
                             recycling_weight=recycling_weight, variance_diagnostic_semantics=variance_semantics,
                             slope_p10=float(np.quantile(slopes, .1)), slope_p90=float(np.quantile(slopes, .9)),
                             fraction_slope_zero=float(np.mean(slopes == 0)), fraction_slope_one=float(np.mean(slopes == 1)),
                             bias=float(errors.mean()), bias_mc_se=float(errors.std(ddof=1) / np.sqrt(reps)),
                             rmse=float(np.sqrt(np.mean(errors ** 2))), mse=float(np.mean(errors ** 2)),
                             mse_mc_se=float(np.std(errors ** 2, ddof=1) / np.sqrt(reps)),
                             mean_exact_variance_diagnostic=float(conditional_variance.mean()),
                             variance_diagnostic_mc_se=float(conditional_variance.std(ddof=1) / np.sqrt(reps)),
                             variance_ratio_to_no_pilot_historical=float(conditional_variance.mean() / baseline_variance),
                             mean_estimated_variance=float(variance_estimates.mean()),
                             normal_coverage=float(np.mean(np.abs(errors) <= widths + 1e-12)),
                             normal_mean_halfwidth=float(widths.mean()),
                             unique_selected_tasks=budget, mean_recorded_cost=float(observed_cost.mean()),
                             expected_recorded_cost_fraction=budget / n,
                             mean_recorded_cost_fraction=float(observed_cost.mean() / costs.sum())))
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=HERE / "results/two-stage-2026-10-11-v2")
    parser.add_argument("--repetitions", type=int, default=2000)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if any(args.output.iterdir()):
        raise FileExistsError("Refusing to replace an existing experiment; choose a new empty output directory.")
    started = time.perf_counter()
    exact = exact_tiny_bank_check()
    input_dir = ROOT / "experiments/historical-replay/results"
    outcomes_path, costs_path = input_dir / "swe_v2_outcomes.csv", input_dir / "swe_v2_costs.csv"
    names, ids, labels = bank(outcomes_path)
    cost_names, cost_ids, costs = bank(costs_path)
    if (names, ids) != (cost_names, cost_ids):
        raise ValueError("Cost/label task-model identities differ")
    if labels.shape != (11, 500) or not np.isin(labels, [0, 1]).all():
        raise ValueError("Unexpected audited bank dimensions or outcome support")
    # Common random numbers make pilot-size/method comparisons paired. Each
    # repetition has a separate prespecified seed and a uniform bank permutation.
    seed_start = 202610110000
    permutations = np.stack([np.random.default_rng(seed_start + repeat).permutation(len(ids)) for repeat in range(args.repetitions)])
    rows = []
    for target, name in enumerate(names):
        f, historical_slope = frozen_history(np.delete(labels, target, axis=0))
        rows.extend(replay_model(labels[target], f, historical_slope, costs[target], permutations, name))
    with (args.output / "metrics.csv").open("x", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with (args.output / "exact-tiny-bank.json").open("x") as handle:
        json.dump(exact, handle, indent=2)
        handle.write("\n")
    sources = [Path(__file__), outcomes_path, costs_path, input_dir / "swe_download_manifest.json", input_dir / "swe_source_audit.json"]
    manifest = dict(created_at_utc=datetime.now(timezone.utc).isoformat(), date_local="2026-10-11",
                    runtime_seconds=time.perf_counter() - started, python=platform.python_version(), numpy=np.__version__,
                    config=dict(total_labels=100, pilot_sizes=[0, 10, 25, 50], repetitions=args.repetitions,
                                first_repetition_seed=seed_start, last_repetition_seed=seed_start + args.repetitions - 1,
                                rng="numpy.default_rng/PCG64", sampling="SRS pilot; SRS residual sample from remaining bank; common permutations across methods",
                                split="leave_one_model_out; historical coefficient nested leave-one-historical-model",
                                slope_range=[0, 1], zero_predictor_variance_fallback=0,
                                target="realized finite-bank mean", intervals="fixed-budget Wald approximation only"),
                    input_sha256={str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in sources},
                    paid_model_calls=0, cloud_jobs=0,
                    limitations=["Cross-sectional public model history, not chronological checkpoints.",
                                 "Task-ID and scaffold-version alignment does not prove all serving/task revisions match.",
                                 "Conditional exact-variance diagnostics use full target outcomes after selection, never for tuning.",
                                 "Recorded historical costs are a replay proxy, not measured live savings.",
                                 "Pilot learns a slope; a constant intercept cancels out of remainder correction.",
                                 "An exactly unbiased variance estimator does not make its normal interval finite-sample valid."])
    with (args.output / "manifest.json").open("x") as handle:
        json.dump(manifest, handle, indent=2)
        handle.write("\n")
    print(json.dumps(dict(output=str(args.output), metrics_rows=len(rows), runtime_seconds=manifest["runtime_seconds"])))


if __name__ == "__main__":
    main()
