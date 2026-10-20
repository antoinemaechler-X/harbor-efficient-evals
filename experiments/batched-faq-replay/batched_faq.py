"""NumPy adaptation of FAQ's factor model, active policy, and online updates.

Copyright 2026 Candes Group (upstream algorithm implementation).
Licensed under the Apache License, Version 2.0; see LICENSE.

Modified 2026-10-11: NumPy CPU implementation, frozen statistical batches,
held-out public agent banks, draw-level diagnostics, and variance comparison.
Upstream: skbwu/efficiently-evaluating-llms, commit
10f05caa56ee553f2a3e31195a7313e13922a71b, faq_final.py and factor_models_final.py.

This is an algorithm adaptation, NOT reproduction of the paper's experiments
or tuned hyperparameters. In particular, target labels are fixed and duplicate
draws reuse them; no fresh stochastic agent attempts are simulated.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
from pathlib import Path
import time

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
Z95 = 1.959963984540054


def sigmoid(x):
    return 1 / (1 + np.exp(-np.clip(x, -35, 35)))


def factor_loss_grad(history, U, V):
    logits = U @ V.T
    loss = np.mean(np.logaddexp(0, logits) - history * logits)
    residual = (sigmoid(logits) - history) / history.size
    return float(loss), residual @ V, residual.T @ U


def fit_factors(history, rank=2, epochs=2000, seed=858, learning_rate=.01, weight_decay=.1):
    """FAQ factor objective and AdamW, restricted to historical model rows.

    Rank/regularization are predeclared exploratory settings, not optimized
    on a target or claimed to match the original paper's cross-validation.
    """
    if history.ndim != 2 or not np.isin(history, [0, 1]).all() or history.shape[0] < 2:
        raise ValueError("Need at least two complete historical binary model rows.")
    if type(rank) is not int or rank < 1 or type(epochs) is not int or epochs < 1:
        raise ValueError("Rank and epochs must be positive integers.")
    rng = np.random.default_rng(seed)
    U, V = rng.normal(size=(history.shape[0], rank)), rng.normal(size=(history.shape[1], rank))
    moments = [(np.zeros_like(U), np.zeros_like(U)), (np.zeros_like(V), np.zeros_like(V))]
    initial_loss = factor_loss_grad(history, U, V)[0]
    for epoch in range(1, epochs + 1):
        loss, grad_u, grad_v = factor_loss_grad(history, U, V)
        for parameter, gradient, (first, second) in zip((U, V), (grad_u, grad_v), moments):
            first *= .9
            first += .1 * gradient
            second *= .999
            second += .001 * gradient ** 2
            parameter *= 1 - learning_rate * weight_decay
            parameter -= learning_rate * (first / (1 - .9 ** epoch)) / (np.sqrt(second / (1 - .999 ** epoch)) + 1e-8)
    covariance = np.atleast_2d(np.cov(U, rowvar=False))
    return U, V, covariance, {"initial_training_bce": initial_loss, "final_training_bce": factor_loss_grad(history, U, V)[0]}


def selection_distribution(V, means, covariances, step, budget, beta0=1., rho=.5, gamma=.5, tau=.1):
    """FAQ's hybrid oracle-inspired / active-learning score at a batch boundary."""
    if not 0 < tau <= 1:
        raise ValueError("A strictly positive uniform exploration floor is required.")
    N = len(V)
    p = np.clip(sigmoid(means @ V.T), 1e-12, 1 - 1e-12)
    w = p * (1 - p)
    oracle = np.sqrt(w)
    oracle /= oracle.sum(axis=1, keepdims=True)
    covariances = (covariances + covariances.transpose(0, 2, 1)) / 2
    v_sigma_v = np.einsum("nd,rdk,nk->rn", V, covariances, V)
    gradient = w @ V / N
    projected = np.einsum("rij,rj->ri", covariances, gradient) @ V.T
    active = w * projected ** 2 / np.maximum(1 + w * v_sigma_v, 1e-12)
    totals = active.sum(axis=1, keepdims=True)
    active = np.divide(active, totals, out=np.full_like(active, 1 / N), where=totals > 1e-30)
    mix = max(0., 1 - (step + 1) / (rho * budget)) if rho else 0.
    temper = beta0 * min((step + 1) / (gamma * budget), 1.) if gamma else beta0
    scores = ((1 - mix) * oracle + mix * active) ** temper
    q = (1 - tau) * scores / scores.sum(axis=1, keepdims=True) + tau / N
    return p, q


def update_factors(V, means, covariances, indices, labels):
    """One posterior approximation update, after the entire batch is observed.

    Updates are applied in original draw order, with fresh local state for the
    learning step. Inference always retains pre-batch predictions/probabilities.
    Reused fixed labels update this approximation again as in the upstream
    with-replacement simulation; this is not independent evidence for a model.
    """
    v = V[indices]
    p = sigmoid(np.sum(means * v, axis=1))
    w = p * (1 - p)
    sigma_v = np.einsum("rij,rj->ri", covariances, v)
    denominator = 1 + w * np.sum(v * sigma_v, axis=1)
    covariances -= (w / denominator)[:, None, None] * np.einsum("ri,rj->rij", sigma_v, sigma_v)
    means += np.einsum("rij,rj->ri", covariances, (labels - p)[:, None] * v)


def replay(target, costs, U, V, prior_covariance, budget=100, batch_size=1, repetitions=300, seed=20261011, uniform=False,
           prediction_uniform=False, adapt=True, schedule_within_batch=False):
    """Fixed-budget replay; no training or selection reads unqueried target labels."""
    target, costs, U, V, prior_covariance = [np.asarray(a, dtype=float) for a in (target, costs, U, V, prior_covariance)]
    if target.ndim != 1 or costs.shape != target.shape or V.ndim != 2 or V.shape[0] != target.size:
        raise ValueError("Every target task must have a matching cost and factor row.")
    if U.ndim != 2 or U.shape[1] != V.shape[1] or prior_covariance.shape != (V.shape[1], V.shape[1]):
        raise ValueError("Historical factors and prior covariance dimensions must match.")
    if not all(np.isfinite(a).all() for a in (costs, U, V, prior_covariance)) or np.any(costs < 0) or costs.sum() <= 0:
        raise ValueError("Require finite inputs and nonnegative costs with positive total.")
    if not all(type(v) is int for v in (budget, batch_size, repetitions)) or budget < 2 or batch_size < 1 or repetitions < 2:
        raise ValueError("Require integer budget >=2, repetitions >=2, batch size >=1.")
    if not np.isin(target, [0, 1]).all() or not target.size:
        raise ValueError("Require a nonempty binary target bank.")
    N, R = len(target), repetitions
    rng = np.random.default_rng(seed)
    # Common random numbers across batch sizes and policies, with no label
    # dependence. This makes method comparisons paired from this version on.
    all_uniform_draws = rng.random((R, budget))
    means = np.repeat(U.mean(axis=0)[None, :], R, axis=0)
    covariances = np.repeat(prior_covariance[None, :, :], R, axis=0)
    phi, predicted_means, corrections, weighted_labels = [np.empty((R, budget)) for _ in range(4)]
    draw_indices = np.empty((R, budget), dtype=int)
    rows = np.arange(R)
    for start in range(0, budget, batch_size):
        size = min(batch_size, budget - start)
        if uniform:
            p, q = np.zeros((R, N)), np.full((R, N), 1 / N)
        else:
            p, q = selection_distribution(V, means, covariances, start, budget)
            if prediction_uniform:
                q = np.full((R, N), 1 / N)
        # All batch randomness is drawn before labels are exposed. No completion
        # ordering enters this experiment. CDF rounding is clipped at the end.
        indices = np.empty((R, size), dtype=int)
        selected_p, selected_q = np.empty((R, size)), np.empty((R, size))
        for offset in range(size):
            if offset and schedule_within_batch and not uniform and not prediction_uniform:
                _, q = selection_distribution(V, means, covariances, start + offset, budget)
            cdf = np.cumsum(q, axis=1)
            cdf[:, -1] = 1.
            indices[:, offset] = np.sum(cdf < all_uniform_draws[:, start + offset, None], axis=1)
            selected_p[:, offset] = p[rows, indices[:, offset]]
            selected_q[:, offset] = q[rows, indices[:, offset]]
        for offset in range(size):
            selected = indices[:, offset]
            observed = target[selected]  # Only sampled labels are exposed here.
            correction = (observed - selected_p[:, offset]) / (N * selected_q[:, offset])
            t = start + offset
            phi[:, t] = p.mean(axis=1) + correction
            predicted_means[:, t] = p.mean(axis=1)
            corrections[:, t] = correction
            weighted_labels[:, t] = observed / (N * selected_q[:, offset])
            draw_indices[:, t] = selected
        if not uniform and adapt:
            for offset in range(size):
                selected = indices[:, offset]
                update_factors(V, means, covariances, selected, target[selected])
    estimates = phi.mean(axis=1)
    increment_variance = phi.var(axis=1, ddof=1) / budget
    eq9_raw = ((corrections ** 2).mean(axis=1) - ((weighted_labels.mean(axis=1)[:, None] - predicted_means) ** 2).mean(axis=1)) / budget
    seen = np.zeros((R, N), dtype=bool)
    np.put_along_axis(seen, draw_indices, True, axis=1)
    truth = float(target.mean())
    squared_error = (estimates - truth) ** 2
    summary = {
        "draws": budget, "batch_size": batch_size, "repetitions": R,
        "target_score": truth, "bias": float(estimates.mean() - truth),
        "bias_monte_carlo_se": float(estimates.std(ddof=1) / np.sqrt(R)),
        "rmse": float(np.sqrt(squared_error.mean())),
        "mse": float(squared_error.mean()),
        "mse_monte_carlo_se": float(squared_error.std(ddof=1) / np.sqrt(R)),
        "mean_increment_variance_estimate": float(increment_variance.mean()),
        "normal_increment_coverage": float((np.abs(estimates - truth) <= Z95 * np.sqrt(increment_variance)).mean()),
        "normal_increment_mean_width": float((2 * Z95 * np.sqrt(increment_variance)).mean()),
        "normal_eq9_coverage": float((np.abs(estimates - truth) <= Z95 * np.sqrt(np.maximum(eq9_raw, 0))).mean()),
        "eq9_negative_fraction": float((eq9_raw < 0).mean()),
        "mean_distinct_labels": float(seen.sum(axis=1).mean()),
        "mean_cached_replay_cost_fraction": float((seen @ costs).mean() / costs.sum()),
        "mean_charge_each_draw_cost_fraction": float(costs[draw_indices].sum(axis=1).mean() / costs.sum()),
        "interval_warning": "Both normal intervals are asymptotic diagnostics, not finite-N guarantees.",
    }
    return summary, {"estimates": estimates, "draw_indices": draw_indices, "phi": phi}


def read_bank(path):
    with path.open() as stream:
        rows = list(csv.reader(stream))
    return rows[0][1:], [r[0] for r in rows[1:]], np.array([[float(x) for x in r[1:]] for r in rows[1:]]).T


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main(args):
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise FileExistsError("Use an empty output directory to preserve completed evidence.")
    inputs = ROOT / "experiments/historical-replay/results"
    labels_path, costs_path = inputs / "swe_v2_outcomes.csv", inputs / "swe_v2_costs.csv"
    names, ids, labels = read_bank(labels_path)
    cost_names, cost_ids, costs = read_bank(costs_path)
    if names != cost_names or ids != cost_ids:
        raise ValueError("Outcome and cost identities do not match.")
    config = dict(rank=args.rank, epochs=2000, factor_seed=858, learning_rate=.01, weight_decay=.1,
                  beta0=1., rho=.5, gamma=.5, tau=.1, budget=args.budget,
                  repetitions=args.repetitions, simulation_seed=20261011,
                  batch_sizes=sorted(set([1, 5, 20, args.budget])), split="leave_one_model_out",
                  include_policy_ablations=args.ablations, schedule_ablation=args.schedule_ablation,
                  rng_layout="precomputed repetitions x budget; paired uniforms across methods")
    rows, fits = [], []
    started = time.perf_counter()
    for j, name in enumerate(names):
        history = np.delete(labels, j, axis=0)
        U, V, covariance, diagnostic = fit_factors(history, rank=args.rank)
        fits.append(dict(target=name, historical_models=len(history), **diagnostic))
        for batch in config["batch_sizes"]:
            summary, _ = replay(labels[j], costs[j], U, V, covariance, args.budget, batch,
                                args.repetitions, config["simulation_seed"] + j)
            rows.append(dict(target=name, method="faq_batch", **summary))
        summary, _ = replay(labels[j], costs[j], U, V, covariance, args.budget, args.budget,
                            args.repetitions, config["simulation_seed"] + j, uniform=True)
        rows.append(dict(target=name, method="uniform_with_replacement", **summary))
        if args.ablations:
            for method, prediction_uniform, adapt in (("frozen_prediction_uniform", True, False),
                                                       ("adaptive_prediction_uniform", True, True),
                                                       ("frozen_prediction_scheduled_policy", False, False)):
                summary, _ = replay(labels[j], costs[j], U, V, covariance, args.budget, 1,
                                    args.repetitions, config["simulation_seed"] + j,
                                    prediction_uniform=prediction_uniform, adapt=adapt)
                rows.append(dict(target=name, method=method, **summary))
        if args.schedule_ablation:
            for batch in config["batch_sizes"]:
                if batch == 1:
                    continue
                summary, _ = replay(labels[j], costs[j], U, V, covariance, args.budget, batch,
                                    args.repetitions, config["simulation_seed"] + j, schedule_within_batch=True)
                rows.append(dict(target=name, method="faq_batch_scheduled_governors", **summary))
        print(f"Completed target {j + 1}/{len(names)}: {name}", flush=True)
    write_csv(output / "replay_metrics.csv", rows)
    write_csv(output / "factor_diagnostics.csv", fits)
    source_paths = [Path(__file__), labels_path, costs_path,
                    ROOT / "vendor/efficiently-evaluating-llms/faq_final.py",
                    ROOT / "vendor/efficiently-evaluating-llms/factor_models_final.py"]
    manifest = dict(date_local="2026-10-11", date_utc="2026-10-12", config=config,
                    python=platform.python_version(), numpy=np.__version__,
                    elapsed_seconds=time.perf_counter() - started,
                    input_hashes={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths},
                    paid_model_calls=0, cloud_jobs=0,
                    target="realized fixed binary outcome bank of each held-out model",
                    limitations=["Historical model rows are cross-sectional, not a chronological checkpoint series.",
                                 "Historical and target tasks deliberately overlap; target model labels are hidden until queried.",
                                 "Prespecified rank and policy settings differ from paper's validation and are not tuned on target models.",
                                 "Same scaffold version does not establish every prompt/serving setting or task revision matches.",
                                 "Cached duplicate costs are retrospective accounting proxies, not measured live savings.",
                                 "Exact unbiasedness does not give exact normal confidence coverage."])
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"elapsed_seconds": manifest["elapsed_seconds"], "metrics_rows": len(rows)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=HERE / "results/2026-10-11-rank2")
    parser.add_argument("--rank", type=int, default=2)
    parser.add_argument("--budget", type=int, default=100)
    parser.add_argument("--repetitions", type=int, default=300)
    parser.add_argument("--ablations", action="store_true")
    parser.add_argument("--schedule-ablation", action="store_true")
    main(parser.parse_args())
