"""Paired, fixed-budget batch-10 FAQ replay on the frozen full SWE bank.

No new agent executions. Predictions and probabilities are assigned before any
outcome from the same statistical batch is read. Ten assignments may require
fewer than ten new executions because this is with-replacement cached-label
replay. Policy components adapt the existing Apache-2.0 FAQ implementation;
see ../batched-faq-replay/LICENSE and its upstream source attribution.

Copyright 2026 Candes Group (upstream algorithm implementation).
Licensed under the Apache License, Version 2.0; see ../batched-faq-replay/LICENSE.
Modified 2026-10-12: batch-10 scheduling, paired initializer sensitivities,
fixed-lambda confidence diagnostics, and immutable full-bank replay outputs.
Upstream: skbwu/efficiently-evaluating-llms commit
10f05caa56ee553f2a3e31195a7313e13922a71b, faq_final.py and factor_models_final.py.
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
sys.path.insert(0, str(ROOT / "experiments/batched-faq-replay"))
from batched_faq import fit_factors, sigmoid, update_factors
from run_replay import load_matrix, seed_for

Z95 = 1.959963984540054
METHODS = (
    "uniform_with_replacement", "frozen_prediction_uniform", "faq_sequential",
    "faq_batch10_scheduled", "faq_preplanned_initial", "faq_preplanned_scheduled",
    "faq_batch10_warm10", "faq_batch10_cov4",
)
DEFAULT_BUDGETS = (20, 50, 100, 200, 400)
COHORT = "declared_single_attempt"


def state_components(V, means, covariance):
    """FAQ state-dependent scores, computed once per frozen batch.

    Arithmetic follows selection_distribution in the existing implementation;
    keeping its governors separate avoids redundant factor computations inside
    a batch without changing the prescribed per-draw schedule.
    """
    N = len(V)
    p = np.clip(sigmoid(means @ V.T), 1e-12, 1 - 1e-12)
    w = p * (1 - p)
    oracle = np.sqrt(w)
    oracle /= oracle.sum(axis=1, keepdims=True)
    covariance = (covariance + covariance.transpose(0, 2, 1)) / 2
    v_sigma_v = np.einsum("nd,rdk,nk->rn", V, covariance, V)
    gradient = w @ V / N
    projected = np.einsum("rij,rj->ri", covariance, gradient) @ V.T
    active = w * projected ** 2 / np.maximum(1 + w * v_sigma_v, 1e-12)
    totals = active.sum(axis=1, keepdims=True)
    active = np.divide(active, totals, out=np.full_like(active, 1 / N), where=totals > 1e-30)
    return p, oracle, active


def governors(step, budget):
    return max(0., 1 - (step + 1) / (.5 * budget)), min((step + 1) / (.5 * budget), 1.)


def scheduled_proposal(oracle, active, step, budget, tau=.1):
    mix, temper = governors(step, budget)
    scores = ((1 - mix) * oracle + mix * active) ** temper
    return (1 - tau) * scores / scores.sum(axis=1, keepdims=True) + tau / scores.shape[1]


def fixed_lambda_interval(estimate, width_squared_sum, budget, alpha=.05, reference_width=2.):
    """Nonasymptotic bound for predictable adaptive supports, fixed lambda.

    Conditional Hoeffding gives E exp(±λΣ(phi−theta)−λ²Σw²/8) ≤ 1.
    Markov plus the two-sided union bound gives the radius below even when the
    observed support widths are random. Lambda is chosen BEFORE labels from a
    declared reference width, not optimized after seeing width_squared_sum.
    """
    if not 0 < alpha < 1 or not np.isfinite(reference_width) or reference_width <= 0 or budget < 1:
        raise ValueError("Invalid confidence-bound settings")
    if not np.isfinite(estimate).all() or not np.isfinite(width_squared_sum).all() or np.any(np.asarray(width_squared_sum) < 0):
        raise ValueError("Require finite estimates and nonnegative squared support sums")
    log_term = np.log(2 / alpha)
    lam = np.sqrt(8 * log_term / (budget * reference_width ** 2))
    radius = log_term / (lam * budget) + lam * width_squared_sum / (8 * budget)
    return np.maximum(estimate - radius, 0), np.minimum(estimate + radius, 1), radius


def replay_method(target, U, V, prior_covariance, budget, uniforms, method):
    """One method on shared R×B uniform draws; target is read only after assignment."""
    target, U, V, prior_covariance, uniforms = [np.asarray(x, dtype=float) for x in (target, U, V, prior_covariance, uniforms)]
    if method not in METHODS or type(budget) is not int or budget < 2:
        raise ValueError("Unknown method or invalid fixed budget")
    if target.ndim != 1 or not target.size or not np.isin(target, [0, 1]).all():
        raise ValueError("Require the complete fixed binary submission-score bank")
    if U.ndim != 2 or U.shape[0] < 2 or U.shape[1] < 1 or V.ndim != 2 or V.shape != (len(target), U.shape[1]) or prior_covariance.shape != (U.shape[1], U.shape[1]):
        raise ValueError("Factor dimensions must represent every task")
    if uniforms.ndim != 2 or uniforms.shape[1] != budget or not uniforms.shape[0] or not np.all((uniforms >= 0) & (uniforms < 1)):
        raise ValueError("Require an R×budget matrix of independent uniforms in [0,1)")
    if not all(np.isfinite(x).all() for x in (U, V, prior_covariance, uniforms)):
        raise ValueError("Nonfinite factor or randomization input")
    N, R = len(target), len(uniforms)
    uniform = method == "uniform_with_replacement"
    prediction_uniform = method == "frozen_prediction_uniform"
    adapt = method in {"faq_sequential", "faq_batch10_scheduled", "faq_batch10_warm10", "faq_batch10_cov4"}
    scheduled = method in {"faq_batch10_scheduled", "faq_preplanned_scheduled", "faq_batch10_warm10", "faq_batch10_cov4"}
    batch_size = 1 if method == "faq_sequential" else (10 if adapt else budget)
    means = np.repeat(U.mean(axis=0)[None, :], R, axis=0)
    scale = 4. if method == "faq_batch10_cov4" else 1.
    covariance = np.repeat((scale * prior_covariance)[None, :, :], R, axis=0)
    phi, predictions, corrections, weighted_labels = [np.empty((R, budget)) for _ in range(4)]
    draw_indices = np.empty((R, budget), dtype=np.int32)
    selected_probabilities = np.empty((R, budget))
    support_width_squared_sum = np.zeros(R)
    rows = np.arange(R)

    for start in range(0, budget, batch_size):
        size = min(batch_size, budget - start)
        if uniform:
            p = np.zeros((R, N))
            oracle = active = None
        else:
            p, oracle, active = state_components(V, means, covariance)
        mean_p = p.mean(axis=1)
        indices = np.empty((R, size), dtype=np.int32)
        selected_p, selected_q = np.empty((R, size)), np.empty((R, size))
        previous_key = None
        # Selection phase: no access to target values, including inside warmup.
        for offset in range(size):
            t = start + offset
            force_uniform = uniform or prediction_uniform or (method == "faq_batch10_warm10" and t < 10)
            step = t if scheduled else start
            key = "uniform" if force_uniform else governors(step, budget)
            if key != previous_key:
                q = np.full((R, N), 1 / N) if force_uniform else scheduled_proposal(oracle, active, step, budget)
                cdf = np.cumsum(q, axis=1)
                cdf[:, -1] = 1.
                width = np.max((1 - p) / (N * q), axis=1) + np.max(p / (N * q), axis=1)
                previous_key = key
            selected = np.sum(cdf < uniforms[:, t, None], axis=1)
            indices[:, offset] = selected
            selected_p[:, offset] = p[rows, selected]
            selected_q[:, offset] = q[rows, selected]
            support_width_squared_sum += width ** 2
        # Estimation phase: every assignment, including all warmup draws, enters.
        for offset in range(size):
            selected = indices[:, offset]
            observed = target[selected]
            correction = (observed - selected_p[:, offset]) / (N * selected_q[:, offset])
            t = start + offset
            phi[:, t] = mean_p + correction
            predictions[:, t] = mean_p
            corrections[:, t] = correction
            weighted_labels[:, t] = observed / (N * selected_q[:, offset])
            draw_indices[:, t] = selected
            selected_probabilities[:, t] = selected_q[:, offset]
        # Learning phase: updates only after the whole batch has been accounted.
        if adapt:
            for offset in range(size):
                selected = indices[:, offset]
                update_factors(V, means, covariance, selected, target[selected])

    estimate = phi.mean(axis=1)
    increment_variance = phi.var(axis=1, ddof=1) / budget
    eq9_variance = ((corrections ** 2).mean(axis=1) - ((weighted_labels.mean(axis=1)[:, None] - predictions) ** 2).mean(axis=1)) / budget
    increment_halfwidth = Z95 * np.sqrt(increment_variance)
    eq9_halfwidth = Z95 * np.sqrt(np.maximum(eq9_variance, 0))
    robust_lower, robust_upper, robust_radius = fixed_lambda_interval(estimate, support_width_squared_sum, budget)
    seen = np.zeros((R, N), dtype=bool)
    np.put_along_axis(seen, draw_indices, True, axis=1)
    result = {
        "estimate": estimate, "error": estimate - target.mean(),
        "increment_variance": increment_variance, "eq9_variance_raw": eq9_variance,
        "increment_halfwidth": increment_halfwidth, "eq9_halfwidth": eq9_halfwidth,
        "increment_lower": estimate - increment_halfwidth, "increment_upper": estimate + increment_halfwidth,
        "eq9_lower": estimate - eq9_halfwidth, "eq9_upper": estimate + eq9_halfwidth,
        "robust_lower": robust_lower, "robust_upper": robust_upper, "robust_radius_unclipped": robust_radius,
        "distinct_labels": seen.sum(axis=1), "support_width_squared_sum": support_width_squared_sum,
    }
    return result, {"phi": phi, "draw_indices": draw_indices, "selected_q": selected_probabilities}


def summarize(result, truth):
    errors = result["error"]
    R = len(errors)
    summary = {"repetitions": R, "truth": float(truth), "bias": float(errors.mean()),
               "bias_mc_se": float(errors.std(ddof=1) / np.sqrt(R)),
               "mse": float(np.mean(errors ** 2)), "rmse": float(np.sqrt(np.mean(errors ** 2))),
               "mse_mc_se": float(np.std(errors ** 2, ddof=1) / np.sqrt(R)),
               "mean_distinct_labels": float(result["distinct_labels"].mean()),
               "eq9_negative_fraction": float(np.mean(result["eq9_variance_raw"] < 0))}
    for name in ("increment", "eq9", "robust"):
        lo, hi = result[f"{name}_lower"], result[f"{name}_upper"]
        summary[f"{name}_coverage"] = float(np.mean((lo <= truth) & (truth <= hi)))
        summary[f"{name}_mean_full_width"] = float(np.maximum(hi - lo, 0).mean())
        summary[f"{name}_empty_fraction"] = float(np.mean(lo > hi))
    return summary


def paired_rows(results, target, budget):
    rows = []
    for reference in ("uniform_with_replacement", "faq_sequential", "faq_batch10_scheduled"):
        if reference not in results:
            continue
        for method, values in results.items():
            delta = values["error"] ** 2 - results[reference]["error"] ** 2
            rows.append({"target": target, "budget": budget, "method": method, "reference": reference,
                         "repetitions": len(delta), "paired_mse_difference": float(delta.mean()),
                         "paired_mse_difference_mc_se": float(delta.std(ddof=1) / np.sqrt(len(delta))),
                         "paired_mean_distinct_difference": float(np.mean(values["distinct_labels"] - results[reference]["distinct_labels"]))})
    return rows


def write_json(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write("\n")


def write_csv(path, rows):
    with path.open("x", newline="") as stream:
        if not rows:
            return
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen_inputs():
    outcomes = HERE / "results/outcomes.csv"
    cohorts_path = HERE / "results/replay_cohorts.json"
    prior = HERE / "results/2026-10-11-submission-score"
    reference = json.loads((prior / "manifest.json").read_text())
    for path in (outcomes, cohorts_path):
        if sha256(path) != reference["source_hashes"][str(path.relative_to(ROOT))]:
            raise ValueError("The audited matrix/cohort differs from the frozen earlier replay")
    ids, names, values = load_matrix(outcomes)
    selected = json.loads(cohorts_path.read_text())[COHORT]
    with (prior / "factor_fits.csv").open() as stream:
        targets = [row["target"] for row in csv.DictReader(stream) if row["cohort"] == COHORT]
    bank = values[:, [names.index(name) for name in selected]]
    if bank.shape != (2294, 15) or len(targets) != 5 or len(set(targets)) != 5 or not set(targets) <= set(selected) or not np.isin(bank, [0, 1]).all():
        raise ValueError("Require the frozen full2294/primary15/latest5 design")
    source_paths = [outcomes, cohorts_path, prior / "factor_fits.csv", prior / "manifest.json",
                    Path(__file__), HERE / "run_replay.py", ROOT / "experiments/batched-faq-replay/batched_faq.py"]
    return ids, selected, bank, targets, {str(p.relative_to(ROOT)): sha256(p) for p in source_paths}


def run(args):
    if args.output.exists():
        raise FileExistsError("Use a fresh output directory; prior evidence is immutable")
    if type(args.repetitions) is not int or args.repetitions < 2:
        raise ValueError("Require at least two repetitions")
    if not args.budgets or any(type(B) is not int or B < 2 for B in args.budgets) or len(set(args.budgets)) != len(args.budgets):
        raise ValueError("Require unique fixed budgets >=2")
    if not args.methods or len(set(args.methods)) != len(args.methods) or not set(args.methods) <= set(METHODS):
        raise ValueError("Require distinct supported methods")
    ids, names, labels, targets, source_hashes = frozen_inputs()
    if args.targets:
        if not set(args.targets) <= set(targets):
            raise ValueError("Target overrides may only select a subset of the frozen five")
        targets = [target for target in targets if target in args.targets]
    args.output.mkdir(parents=True)
    protocol = {"created_at_utc": datetime.now(timezone.utc).isoformat(), "status": "planned_before_fit_or_replay",
                "population": len(ids), "task_id_order_sha256": hashlib.sha256("\n".join(ids).encode()).hexdigest(),
                "cohort": COHORT, "condition_names": names, "targets": targets,
                "histories": {target: [name for name in names if name != target] for target in targets},
                "endpoint": "Fixed recorded full-denominator submission-resolution indicator; official missing/error nonresolution remains zero.",
                "config": {"budgets": args.budgets, "repetitions": args.repetitions, "methods": args.methods,
                           "seed": args.seed, "rank": 2, "epochs": 2000, "factor_seed": 858,
                           "learning_rate": .01, "weight_decay": .1, "beta0": 1., "rho": .5, "gamma": .5, "tau": .1,
                           "covariance_sensitivity_scale": 4., "warmup_uniform_draws": 10,
                           "alpha": .05, "fixed_lambda_reference_width": 2.,
                           "fixed_lambda_by_budget": {B: float(np.sqrt(8*np.log(40)/(4*B))) for B in args.budgets}},
                "randomization": "PCG64 R×B uniforms, shared across methods; old seed_for(seed,cohort,target,'full',B). Each budget is a fresh fixed-horizon run, not a prefix of a longer schedule.",
                "confidence": {"eq9_and_increment": "Unclipped normal diagnostic intervals; Eq9 negative variance clamped only for square root, frequency retained.",
                               "robust": "Conditional Hoeffding exponential bound, one lambda predeclared from B and reference_width2; supports frozen before each assignment; clipped to[0,1]."},
                "contracts": ["Every target excluded from its14 historical conditions; histories can be later submissions, not chronological checkpoint transfer.",
                              "Every statistical batch assigned before its labels; warmup10 observations remain in the estimator and posterior learning.",
                              "With-replacement duplicates reuse fixed recorded outcomes; batch10 need not mean10 new physical executions.",
                              "Only number of distinct outcomes and draw count measured; no money/walltime/cost-saving estimate.",
                              "Coldstart here means target-model initialization/warmup, not FAQ's separate new-benchmark question-factor-transfer setting.",
                              "Normal-width ESS is a paper-style proxy relative to matched fixed-budget uniformWR, not published Bernoulli-baseline ESS reproduction."],
                "source_hashes": source_hashes, "python": platform.python_version(), "numpy": np.__version__,
                "paid_model_calls": 0, "cloud_jobs": 0}
    write_json(args.output / "planned_manifest.json", protocol)
    all_metrics, all_pairs, fits = [], [], []
    started = time.perf_counter()
    for target_index, target_name in enumerate(targets):
        target_col = names.index(target_name)
        history = np.delete(labels.T, target_col, axis=0)
        U, V, covariance, fit = fit_factors(history, rank=2, epochs=2000, seed=858)
        fits.append({"target": target_name, "history_count": len(history), **fit})
        metrics, pairs = [], []
        for budget in args.budgets:
            seed = seed_for(args.seed, COHORT, target_name, "full", budget)
            uniforms = np.random.default_rng(seed).random((args.repetitions, budget))
            results = {}
            for method in args.methods:
                result, _ = replay_method(labels[:, target_col], U, V, covariance, budget, uniforms, method)
                results[method] = result
                metrics.append({"target": target_name, "budget": budget, "method": method,
                                "population": len(ids), **summarize(result, labels[:, target_col].mean())})
            pairs.extend(paired_rows(results, target_name, budget))
            payload = {key: np.stack([results[method][key] for method in args.methods]) for key in results[args.methods[0]]}
            payload.update(methods=np.array(args.methods), target=np.array(target_name), budget=np.array(budget),
                           truth=np.array(labels[:, target_col].mean()), seed=np.array(seed, dtype=np.uint64),
                           fixed_lambda=np.array(np.sqrt(8*np.log(40)/(4*budget))),
                           confidence_alpha=np.array(.05), fixed_lambda_reference_width=np.array(2.))
            with (args.output / f"replicates-target{target_index:02d}-B{budget}.npz").open("xb") as stream:
                np.savez_compressed(stream, **payload)
            print(f"Completed target {target_index+1}/{len(targets)}, B={budget}, methods={len(args.methods)}", flush=True)
        write_csv(args.output / f"metrics-target{target_index:02d}.csv", metrics)
        write_csv(args.output / f"paired-target{target_index:02d}.csv", pairs)
        write_json(args.output / f"checkpoint-target{target_index:02d}.json", {"target": target_name, "status": "complete", "fit": fits[-1], "budgets": args.budgets, "elapsed_seconds": time.perf_counter()-started})
        all_metrics.extend(metrics)
        all_pairs.extend(pairs)
    write_csv(args.output / "metrics.csv", all_metrics)
    write_csv(args.output / "paired_differences.csv", all_pairs)
    write_csv(args.output / "factor_fits.csv", fits)
    changed = [path for path, sha in source_hashes.items() if sha256(ROOT / path) != sha]
    if changed:
        raise RuntimeError("Source/input changed during computation; preserve outputs but do not certify: " + ", ".join(changed))
    write_json(args.output / "completion.json", {"status": "complete", "elapsed_seconds": time.perf_counter()-started,
               "metrics_rows": len(all_metrics), "paired_rows": len(all_pairs),
               "output_hashes": {p.name: sha256(p) for p in args.output.iterdir() if p.is_file()},
               "all_targets_completed": targets})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE / "results/2026-10-12-batch10-study")
    parser.add_argument("--budgets", type=int, nargs="+", default=list(DEFAULT_BUDGETS))
    parser.add_argument("--methods", nargs="+", choices=METHODS, default=list(METHODS))
    parser.add_argument("--repetitions", type=int, default=200)
    parser.add_argument("--seed", type=int, default=20261012)
    parser.add_argument("--targets", nargs="+")
    run(parser.parse_args())
