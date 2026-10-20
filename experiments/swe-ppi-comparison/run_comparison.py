"""Matched finite-bank PPI-style control variates on existing SWE outcomes.

Custom scalar-slope adaptations, not reproductions of PPI++ or Cross-PPI.
Target outcomes are fixed recorded scores; randomization is iid uniform draws
with replacement. Historical prediction means are known exactly over the bank.
FAQ results are read from completed evidence, never rerun here.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
import time

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "experiments/swe-full-replay"))
sys.path.insert(0, str(ROOT / "experiments/faq-math-audit"))
from batch10_study import frozen_inputs, fit_factors, sigmoid, seed_for, COHORT
from two_stage_replay import clipped_slope, frozen_history

REFERENCE = ROOT / "experiments/swe-full-replay/results/2026-10-12-batch10-study"
BUDGETS = (20, 50, 100, 200, 400)
REUSED = ("uniform_with_replacement", "frozen_prediction_uniform", "faq_sequential", "faq_batch10_scheduled")
NEW = ("historical_mean_unit", "historical_mean_history_lambda", "historical_mean_plugin_lambda",
       "historical_mean_crossfit_lambda", "factor_plugin_lambda", "factor_crossfit_lambda")
METHODS = REUSED + NEW
Z95 = 1.959963984540054


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write("\n")


def write_csv(path, rows):
    with path.open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def uniform_indices(uniforms, population):
    """Match the earlier FAQ runner's cumulative-probability arithmetic."""
    cdf = np.cumsum(np.full(population, 1 / population))
    cdf[-1] = 1.
    return np.searchsorted(cdf, uniforms, side="left")


def evaluate_draws(y, f, indices, mode, historical_lambda=1., alpha=.05):
    """Fixed/power-tuned/crossfit scalar correction on shared iid draw indices.

    In crossfit mode the first half uses a coefficient trained on the second
    half and vice versa. Fold assignment is by draw position, not task ID.
    Returned normal variance is only an approximate diagnostic for fitted
    coefficients; crossfit fold dependence is not silently treated as zero.
    """
    y, f = np.asarray(y, dtype=float), np.asarray(f, dtype=float)
    indices = np.asarray(indices)
    if y.ndim != 1 or len(y) < 2 or f.shape != y.shape or not np.isin(y, (0, 1)).all():
        raise ValueError("Require a complete fixed binary bank and one prediction per task")
    if not np.isfinite(f).all() or np.any((f < 0) | (f > 1)):
        raise ValueError("Predictions must lie in [0,1]")
    if indices.ndim != 2 or indices.shape[1] < 4 or not np.issubdtype(indices.dtype, np.integer) or np.any((indices < 0) | (indices >= len(y))):
        raise ValueError("Require R by B integer indices and B>=4")
    if mode not in ("unit", "history", "plugin", "crossfit") or not 0 <= historical_lambda <= 1 or not 0 < alpha < 1:
        raise ValueError("Invalid coefficient or confidence specification")
    R, B = indices.shape
    sampled_y, sampled_f = y[indices], f[indices]
    lambdas = np.empty((R, B))
    if mode in ("unit", "history"):
        lambdas.fill(1. if mode == "unit" else historical_lambda)
    elif mode == "plugin":
        lambdas[:] = clipped_slope(sampled_y, sampled_f)[:, None]
    else:
        split = B // 2
        lambdas[:, :split] = clipped_slope(sampled_y[:, split:], sampled_f[:, split:])[:, None]
        lambdas[:, split:] = clipped_slope(sampled_y[:, :split], sampled_f[:, :split])[:, None]
    phi = f.mean()*lambdas + sampled_y - lambdas*sampled_f
    estimates = phi.mean(axis=1)
    variance = phi.var(axis=1, ddof=1)/B
    normal_halfwidth = Z95*np.sqrt(variance)
    spread = np.ptp(f)
    if mode in ("unit", "history"):
        robust_radius = (1+lambdas[:, 0]*spread)*np.sqrt(np.log(2/alpha)/(2*B))
    elif mode == "plugin":
        # Both fixed endpoint estimates (lambda0 and lambda1) are covered
        # simultaneously; any data-chosen convex combination is then covered.
        robust_radius = (1+lambdas[:, 0]*spread)*np.sqrt(np.log(4/alpha)/(2*B))
    else:
        # Conditional on the opposite fold, its fitted coefficient is fixed.
        # Union the two conditional events; no fold-independence assumption.
        n1, n2 = B//2, B-B//2
        r1 = (1+lambdas[:, 0]*spread)*np.sqrt(np.log(4/alpha)/(2*n1))
        r2 = (1+lambdas[:, -1]*spread)*np.sqrt(np.log(4/alpha)/(2*n2))
        robust_radius = (n1*r1+n2*r2)/B
    seen = np.zeros((R, len(y)), dtype=bool)
    np.put_along_axis(seen, indices, True, axis=1)
    return {"estimate": estimates, "error": estimates-y.mean(), "variance_estimate": variance,
            "normal_halfwidth": normal_halfwidth, "normal_lower": estimates-normal_halfwidth,
            "normal_upper": estimates+normal_halfwidth,
            "robust_lower": np.maximum(estimates-robust_radius, 0),
            "robust_upper": np.minimum(estimates+robust_radius, 1),
            "robust_radius_unclipped": robust_radius,
            "lambda_mean": lambdas.mean(axis=1), "lambda_first_fold": lambdas[:, 0],
            "lambda_second_fold": lambdas[:, -1], "distinct_labels": seen.sum(axis=1)}


def reuse_result(saved, method):
    i = saved["methods"].tolist().index(method)
    estimates = saved["estimate"][i]
    return {"estimate": estimates, "error": saved["error"][i],
            "variance_estimate": saved["increment_variance"][i],
            "normal_halfwidth": saved["increment_halfwidth"][i],
            "normal_lower": saved["increment_lower"][i], "normal_upper": saved["increment_upper"][i],
            "robust_lower": saved["robust_lower"][i], "robust_upper": saved["robust_upper"][i],
            "robust_radius_unclipped": saved["robust_radius_unclipped"][i],
            # A scalar lambda is not the tuning parameter of adaptive FAQ.
            "lambda_mean": np.full_like(estimates, np.nan),
            "lambda_first_fold": np.full_like(estimates, np.nan),
            "lambda_second_fold": np.full_like(estimates, np.nan),
            "distinct_labels": saved["distinct_labels"][i]}


def summarize(result, truth):
    err, lam = result["error"], result["lambda_mean"]
    R = len(err)
    out = {"repetitions": R, "truth": float(truth), "bias": float(err.mean()),
           "bias_mc_se": float(err.std(ddof=1)/np.sqrt(R)), "mse": float(np.mean(err**2)),
           "mse_mc_se": float(np.std(err**2, ddof=1)/np.sqrt(R)), "rmse": float(np.sqrt(np.mean(err**2))),
           "empirical_variance": float(np.var(result["estimate"], ddof=1)),
           "mean_variance_estimate": float(result["variance_estimate"].mean()),
           "mean_distinct_labels": float(result["distinct_labels"].mean()),
           "lambda_mean": float(lam.mean()) if np.isfinite(lam).all() else None,
           "lambda_p10": float(np.quantile(lam, .1)) if np.isfinite(lam).all() else None,
           "lambda_p90": float(np.quantile(lam, .9)) if np.isfinite(lam).all() else None,
           "lambda_zero_fraction": float(np.mean(lam == 0)) if np.isfinite(lam).all() else None,
           "lambda_one_fraction": float(np.mean(lam == 1)) if np.isfinite(lam).all() else None}
    for kind in ("normal", "robust"):
        lo, hi = result[kind+"_lower"], result[kind+"_upper"]
        out[kind+"_coverage"] = float(np.mean((lo <= truth) & (truth <= hi)))
        out[kind+"_mean_full_width"] = float(np.maximum(hi-lo, 0).mean())
        out[kind+"_empty_fraction"] = float(np.mean(lo > hi))
    return out


def load_design():
    ids, names, labels, targets, hashes = frozen_inputs()
    completed = json.loads((REFERENCE/"completion.json").read_text())
    planned = json.loads((REFERENCE/"planned_manifest.json").read_text())
    if completed["status"] != "complete" or completed["all_targets_completed"] != targets:
        raise ValueError("Reference FAQ study is not the completed frozen five-target run")
    if planned["config"]["repetitions"] != 200 or planned["config"]["budgets"] != list(BUDGETS):
        raise ValueError("Reference randomization grid changed")
    paths = [Path(__file__).resolve(), HERE/"test_comparison.py", HERE/"README.md",
             ROOT/"experiments/faq-math-audit/two_stage_replay.py",
             ROOT/"experiments/historical-replay/replay.py",
             REFERENCE/"planned_manifest.json", REFERENCE/"completion.json"]
    for target_i in range(5):
        for B in BUDGETS:
            path = REFERENCE/f"replicates-target{target_i:02d}-B{B}.npz"
            if sha256(path) != completed["output_hashes"][path.name]:
                raise ValueError("Reference replicate evidence changed: "+path.name)
            paths.append(path)
    hashes.update({str(path.relative_to(ROOT)): sha256(path) for path in paths})
    return ids, names, labels, targets, hashes


def run(args):
    if args.output.exists():
        raise FileExistsError("Preserve completed evidence: choose a new output directory")
    ids, names, labels, targets, hashes = load_design()
    args.output.mkdir(parents=True)
    config = {"budgets": list(BUDGETS), "repetitions": 200, "seed": 20261012,
              "methods": list(METHODS), "population": 2294, "histories_per_target": 14,
              "lambda_bounds": [0, 1], "zero_sample_predictor_variance_fallback": 0,
              "factor_rank": 2, "factor_epochs": 2000, "factor_seed": 858,
              "alpha": .05, "crossfit": "Two fixed folds of iid draw positions, first B//2 and remainder; no task-ID deduplication.",
              "fpc": "None: iid with-replacement draws, exact full-bank prediction mean, fixed recorded outcomes.",
              "lambda_fit": "Sample centered covariance divided by sample centered predictor variance, clipped[0,1]."}
    protocol = {"created_at_utc": datetime.now(timezone.utc).isoformat(), "status": "planned_before_factor_fit_or_replay",
                "config": config, "targets": targets, "condition_names": names,
                "histories": {t: [n for n in names if n != t] for t in targets},
                "task_id_order_sha256": hashlib.sha256("\n".join(ids).encode()).hexdigest(),
                "endpoint": "Fixed full-denominator recorded submission resolution; official missing/error nonresolution stays0.",
                "randomization": "Reuse batch10 seed_for(20261012,declared_single_attempt,target,full,B), R by B PCG64 uniforms and identical uniform CDF mapping.",
                "semantics": ["Fixed unit/history coefficients and iid draw-fold crossfit estimates are exactly design-unbiased; same-sample plugin coefficient can introduce finite-sample bias.",
                              "Normal intervals use residual/increment sample variance divided by B. For fitted coefficients this is only an approximate diagnostic, not an unbiased variance estimate.",
                              "New honest bounds: fixed-coefficient Hoeffding; simultaneous endpoint bound for plugin; conditional fold bounds plus union bound for crossfit.",
                              "Reused FAQ/control honest bounds retain their earlier fixed-lambda construction. Their widths use a different valid construction from the new PPI bounds.",
                              "These are custom finite-bank control-variate adaptations, not faithful PPI++ or Cross-PPI reproductions.",
                              "Exact variance/oracle slopes use full target labels only as post-design diagnostics, never to set the estimator.",
                              "Five targets are an already-inspected exploratory suite, not a new confirmatory holdout. Histories can be later heterogeneous submissions, not chronological checkpoints.",
                              "Repeated task IDs reuse fixed recorded labels. No fresh attempts, execution-time or money savings are measured."],
                "source_hashes": hashes, "python": platform.python_version(), "numpy": np.__version__,
                "paid_model_calls": 0, "cloud_jobs": 0}
    write_json(args.output/"planned_manifest.json", protocol)
    print("Planned manifest SHA256 "+sha256(args.output/"planned_manifest.json"), flush=True)
    if args.plan_only:
        return
    started = time.perf_counter()
    metric_rows, paired, diagnostics, fits, all_results = [], [], [], [], {}
    largest_control_difference = 0.
    for target_i, target in enumerate(targets):
        j = names.index(target)
        history = np.delete(labels.T, j, axis=0)
        historical_f, historical_lambda = frozen_history(history)
        U, V, covariance, fit = fit_factors(history, rank=2, epochs=2000, seed=858)
        factor_f = np.clip(sigmoid(U.mean(axis=0) @ V.T), 1e-12, 1-1e-12)
        fits.append({"target": target, "history_count": len(history), **fit})
        # Predictors and historical coefficients are frozen before target draws.
        y = labels[:, j]
        for predictor_name, f in (("historical_mean", historical_f), ("factor", factor_f)):
            centered_f, centered_y = f-f.mean(), y-y.mean()
            oracle = float(np.clip(np.sum(centered_f*centered_y)/np.sum(centered_f**2), 0, 1)) if np.any(centered_f) else 0.
            diagnostics.append({"target": target, "predictor": predictor_name, "history_lambda": historical_lambda if predictor_name=="historical_mean" else None,
                                "oracle_lambda_post_design": oracle, "mean_prediction": float(f.mean()), "truth": float(y.mean()),
                                "prediction_spread": float(np.ptp(f)), "variance_y": float(np.var(y)),
                                "variance_residual_unit": float(np.var(y-f)), "variance_residual_oracle": float(np.var(y-oracle*f))})
        for B in BUDGETS:
            seed = seed_for(20261012, COHORT, target, "full", B)
            indices = uniform_indices(np.random.default_rng(seed).random((200, B)), len(ids))
            with np.load(REFERENCE/f"replicates-target{target_i:02d}-B{B}.npz") as saved:
                if str(saved["target"]) != target or int(saved["seed"]) != seed or float(saved["truth"]) != float(y.mean()):
                    raise ValueError("Reference target/randomization mismatch")
                results = {method: reuse_result(saved, method) for method in REUSED}
                # Independent arithmetic check of the matched uniform draw map
                # and deterministic factor refit, without rerunning FAQ.
                control = evaluate_draws(y, factor_f, indices, "unit")
                for got, expected in ((y[indices].mean(axis=1), results[REUSED[0]]["estimate"]),
                                      (control["estimate"], results[REUSED[1]]["estimate"])):
                    difference = float(np.max(np.abs(got-expected)))
                    largest_control_difference = max(largest_control_difference, difference)
                    if difference > 2e-14:
                        raise AssertionError("Paired frozen control does not match completed FAQ study")
            for method in NEW:
                f = historical_f if method.startswith("historical_mean") else factor_f
                mode = "history" if method.endswith("history_lambda") else ("plugin" if method.endswith("plugin_lambda") else ("crossfit" if method.endswith("crossfit_lambda") else "unit"))
                results[method] = evaluate_draws(y, f, indices, mode, historical_lambda)
            for method, result in results.items():
                fixed = method in ("historical_mean_unit", "historical_mean_history_lambda")
                coefficient = 1. if method == "historical_mean_unit" else historical_lambda
                metric_rows.append({"target": target, "budget": B, "method": method, "population": len(ids),
                                    **summarize(result, y.mean()),
                                    "exact_fixed_variance": float(np.var(y-coefficient*historical_f)/B) if fixed else None})
                for reference in ("uniform_with_replacement", "frozen_prediction_uniform", "faq_batch10_scheduled", "historical_mean_unit"):
                    delta = result["error"]**2-results[reference]["error"]**2
                    paired.append({"target": target, "budget": B, "method": method, "reference": reference,
                                   "paired_mse_difference": float(delta.mean()), "paired_mse_difference_mc_se": float(delta.std(ddof=1)/np.sqrt(200))})
            payload = {key: np.stack([results[method][key] for method in METHODS]) for key in results[METHODS[0]]}
            payload.update(methods=np.array(METHODS), target=np.array(target), truth=np.array(y.mean()),
                           budget=np.array(B), seed=np.array(seed, dtype=np.uint64), selected_uniform_indices=indices)
            with (args.output/f"replicates-target{target_i:02d}-B{B}.npz").open("xb") as stream:
                np.savez_compressed(stream, **payload)
            all_results[(target, B)] = results
        write_json(args.output/f"checkpoint-target{target_i:02d}.json", {"target": target, "status": "complete", "fit": fit})
        print(f"Completed target {target_i+1}/5", flush=True)
    aggregate, aggregate_pairs = [], []
    for B in BUDGETS:
        for method in METHODS:
            err = np.stack([all_results[(target, B)][method]["error"] for target in targets])
            per_rep_mse = (err**2).mean(axis=0)
            selected_rows = [r for r in metric_rows if r["budget"] == B and r["method"] == method]
            aggregate.append({"budget": B, "method": method, "targets": 5, "repetitions": 200,
                              "mean_target_rmse": float(np.sqrt(np.mean(err**2, axis=1)).mean()),
                              "pooled_rmse": float(np.sqrt(per_rep_mse.mean())), "mean_mse": float(per_rep_mse.mean()),
                              "mean_mse_mc_se": float(per_rep_mse.std(ddof=1)/np.sqrt(200)),
                              "normal_coverage": float(np.mean([r["normal_coverage"] for r in selected_rows])),
                              "normal_mean_full_width": float(np.mean([r["normal_mean_full_width"] for r in selected_rows])),
                              "robust_coverage": float(np.mean([r["robust_coverage"] for r in selected_rows])),
                              "robust_mean_full_width": float(np.mean([r["robust_mean_full_width"] for r in selected_rows])),
                              "mean_distinct_labels": float(np.mean([r["mean_distinct_labels"] for r in selected_rows]))})
            for reference in ("uniform_with_replacement", "frozen_prediction_uniform", "faq_batch10_scheduled", "historical_mean_unit"):
                ref = np.stack([all_results[(target, B)][reference]["error"] for target in targets])
                delta = (err**2-ref**2).mean(axis=0)
                aggregate_pairs.append({"budget": B, "method": method, "reference": reference,
                                        "paired_mean_mse_difference": float(delta.mean()),
                                        "paired_mean_mse_difference_mc_se": float(delta.std(ddof=1)/np.sqrt(200))})
    for filename, rows in (("metrics.csv", metric_rows), ("paired_differences.csv", paired), ("aggregate.csv", aggregate),
                           ("aggregate_paired.csv", aggregate_pairs), ("predictor_diagnostics.csv", diagnostics), ("factor_fits.csv", fits)):
        write_csv(args.output/filename, rows)
    changed = [path for path, expected in hashes.items() if sha256(ROOT/path) != expected]
    if changed:
        raise RuntimeError("Preserve outputs but cannot certify: source changes "+str(changed))
    write_json(args.output/"completion.json", {"status": "complete", "elapsed_seconds": time.perf_counter()-started,
               "metric_rows": len(metric_rows), "aggregate_rows": len(aggregate), "paired_rows": len(paired),
               "maximum_reconstructed_control_difference": largest_control_difference,
               "output_hashes": {p.name: sha256(p) for p in args.output.iterdir() if p.is_file()}})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE/"results/2026-10-12-matched")
    parser.add_argument("--plan-only", action="store_true", help="Write the protocol to a fresh directory without computing results")
    run(parser.parse_args())
