"""Small exact audits of prediction-assisted finite-bank inference.

No models, network, RNG, or external dependencies. These examples investigate
identities and failure modes, not benchmark accuracy or empirical savings.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import platform
from datetime import datetime, timezone
from pathlib import Path
from statistics import NormalDist, mean, variance


def weighted_summary(rows, target):
    mass = sum(row[0] for row in rows)
    expectation = sum(prob * estimate for prob, estimate, *_ in rows)
    actual_variance = sum(prob * (estimate - expectation) ** 2 for prob, estimate, *_ in rows)
    return {
        "probability_mass": mass,
        "target": target,
        "expectation": expectation,
        "bias": expectation - target,
        "variance": actual_variance,
        "mean_estimated_variance_increment_sample": sum(row[0] * row[2] for row in rows),
        "mean_estimated_variance_faq_eq9_unclipped": sum(row[0] * row[3] for row in rows),
        "probability_faq_eq9_negative": sum(row[0] for row in rows if row[3] < -1e-14),
    }


def predictable_batching():
    y, p0, budget = [0, 0, 1], [0.2, 0.7, 0.6], 4
    n = len(y)
    cases = []
    for batch_size in (1, 2, 4):
        rows = []
        for indices in itertools.product(range(n), repeat=budget):
            p = list(p0)
            path_probability = 1.0
            increments, corrections, ht_labels, prediction_means = [], [], [], []
            for start in range(0, budget, batch_size):
                # Predictors and proposals are frozen BEFORE the current batch.
                scores = [math.sqrt(value * (1 - value)) for value in p]
                total = sum(scores)
                q = [0.2 / n + 0.8 * score / total for score in scores] if total else [1 / n] * n
                for index in indices[start:start + batch_size]:
                    path_probability *= q[index]
                    correction = (y[index] - p[index]) / (n * q[index])
                    increments.append(mean(p) + correction)
                    corrections.append(correction)
                    ht_labels.append(y[index] / (n * q[index]))
                    prediction_means.append(mean(p))
                for index in indices[start:start + batch_size]:
                    p[index] = y[index]
            estimate = mean(increments)
            increment_variance_of_mean = variance(increments) / budget
            eq9 = mean(value ** 2 for value in corrections)
            eq9 -= mean((mean(ht_labels) - value) ** 2 for value in prediction_means)
            rows.append((path_probability, estimate, increment_variance_of_mean, eq9 / budget))
        result = weighted_summary(rows, mean(y))
        result["batch_size"] = batch_size
        assert math.isclose(result["probability_mass"], 1.0, abs_tol=1e-12)
        assert abs(result["bias"]) < 1e-12
        assert math.isclose(result["variance"], result["mean_estimated_variance_increment_sample"], abs_tol=1e-12)
        cases.append(result)

    # Same-draw fitting: memorizing current labels annihilates correction terms.
    leakage_y, leakage_p0, leakage_budget = [1, 0, 0, 0], [0.8] * 4, 2
    leaked_estimates = []
    valid_estimates = []
    for indices in itertools.product(range(4), repeat=leakage_budget):
        fitted = list(leakage_p0)
        for index in indices:
            fitted[index] = leakage_y[index]
        leaked_estimates.append(mean(fitted))
        valid_estimates.append(mean(leakage_y[index] for index in indices))
    leakage = {
        "labels": leakage_y,
        "initial_predictions": leakage_p0,
        "budget": leakage_budget,
        "target": mean(leakage_y),
        "predictable_estimator_expectation": mean(valid_estimates),
        "same_draw_memorization_expectation": mean(leaked_estimates),
        "same_draw_memorization_bias": mean(leaked_estimates) - mean(leakage_y),
    }
    assert math.isclose(leakage["same_draw_memorization_expectation"], 0.559375)
    return {"labels": y, "initial_predictions": p0, "budget": budget, "uniform_mixture": 0.2, "cases": cases, "leakage": leakage}


def rare_residual_coverage():
    n, errors, alpha = 89, 1, 0.05
    residual_probability = errors / n
    z = NormalDist().inv_cdf(1 - alpha / 2)
    rows = []
    for budget in (10, 20, 40, 89):
        coverage_eq9 = coverage_bessel = expected_width_eq9 = 0.0
        for hits in range(budget + 1):
            probability = math.comb(budget, hits) * residual_probability ** hits * (1 - residual_probability) ** (budget - hits)
            estimate = hits / budget
            eq9_se = math.sqrt(estimate * (1 - estimate) / budget)
            bessel_se = math.sqrt(estimate * (1 - estimate) / (budget - 1))
            coverage_eq9 += probability * (abs(estimate - residual_probability) <= z * eq9_se + 1e-14)
            coverage_bessel += probability * (abs(estimate - residual_probability) <= z * bessel_se + 1e-14)
            expected_width_eq9 += probability * 2 * z * eq9_se
        rows.append({
            "budget": budget,
            "zero_observed_residual_probability": (1 - residual_probability) ** budget,
            "nominal_coverage": 1 - alpha,
            "actual_coverage_faq_eq9_wald": coverage_eq9,
            "actual_coverage_increment_sample_wald": coverage_bessel,
            "expected_unclipped_width_faq_eq9_wald": expected_width_eq9,
            "true_estimator_standard_deviation": math.sqrt(residual_probability * (1 - residual_probability) / budget),
        })
    return {
        "bank_size": n,
        "incorrect_predictions": errors,
        "predictor": "All-zero predictor on a fixed bank with exactly one positive label; uniform with-replacement draws.",
        "not_a_claim": "This is a PAI stress case, not trained FAQ replay or a contradiction of the asymptotic theorem's positive limiting variance assumption.",
        "cases": rows,
    }


def balanced_rare_residual_coverage():
    # 44 correctly predicted positives, 44 correctly predicted zeros, and one
    # false-negative prediction. Actual mean is 45/89, prediction mean 44/89.
    n, alpha = 89, 0.05
    z = NormalDist().inv_cdf(1 - alpha / 2)
    rows = []
    for budget in (10, 20, 40, 89):
        coverage_eq9 = coverage_increment = negative_probability = mass = 0.0
        for misses in range(budget + 1):
            p_misses = math.comb(budget, misses) * (1 / n) ** misses * (88 / n) ** (budget - misses)
            for correctly_predicted_positives in range(budget - misses + 1):
                prob = p_misses * math.comb(budget - misses, correctly_predicted_positives) * 0.5 ** (budget - misses)
                error = misses / budget - 1 / n
                ht_y_mean = (misses + correctly_predicted_positives) / budget
                eq9 = misses / budget - (ht_y_mean - 44 / n) ** 2
                increment_variance = misses / budget * (1 - misses / budget) / (budget - 1)
                coverage_eq9 += prob * (abs(error) <= z * math.sqrt(max(0.0, eq9) / budget) + 1e-14)
                coverage_increment += prob * (abs(error) <= z * math.sqrt(increment_variance) + 1e-14)
                negative_probability += prob * (eq9 < -1e-14)
                mass += prob
        assert math.isclose(mass, 1.0, abs_tol=1e-12)
        rows.append({"budget": budget, "probability_mass": mass,
                     "actual_coverage_faq_eq9_clamped_wald": coverage_eq9,
                     "actual_coverage_increment_sample_wald": coverage_increment,
                     "probability_faq_eq9_negative": negative_probability,
                     "zero_observed_residual_probability": (88 / n) ** budget})
    return {"bank_size": n, "positive_labels": 45, "false_negative_predictions": 1,
            "true_mean": 45 / n, "prediction_mean": 44 / n, "nominal_coverage": 0.95,
            "method": "Exact multinomial sum, uniform with-replacement draws, binary near-perfect frozen predictor.",
            "cases": rows}


def crossfit_finite_bank_check():
    y, n = [1, 0, 0, 0], 4
    naive, corrected = [], []
    for first, second in itertools.permutations(range(n), 2):
        fold_naive, fold_corrected = [], []
        for train, holdout in ((first, second), (second, first)):
            # A memorizing model trained on one point predicts zero elsewhere.
            f = [0] * n
            f[train] = y[train]
            fold_naive.append(mean(f) + y[holdout] - f[holdout])
            remaining = [j for j in range(n) if j != train]
            fold_corrected.append((y[train] + sum(f[j] for j in remaining)
                                   + len(remaining) * (y[holdout] - f[holdout])) / n)
        naive.append(mean(fold_naive))
        corrected.append(mean(fold_corrected))
    result = {"labels": y, "sample_size": 2, "fold_count": 2, "ordered_samples": len(naive),
              "target": mean(y), "naive_full_bank_imputation_expectation": mean(naive),
              "training_labels_exact_remainder_correction_expectation": mean(corrected)}
    assert math.isclose(result["naive_full_bank_imputation_expectation"], 0.3125)
    assert math.isclose(result["training_labels_exact_remainder_correction_expectation"], mean(y))
    return result


def covariance(x, y):
    return sum((a - mean(x)) * (b - mean(y)) for a, b in zip(x, y)) / (len(x) - 1)


def power_tuning():
    y = [0, 0, 0, 1, 0, 1, 1, 1]
    sample_size = 3
    predictors = {
        "informative": [0.05, 0.1, 0.15, 0.4, 0.6, 0.8, 0.85, 0.95],
        "inverted": [0.95, 0.9, 0.85, 0.6, 0.4, 0.2, 0.15, 0.05],
        "weak": [0.1, 0.9, 0.2, 0.8, 0.3, 0.7, 0.4, 0.6],
    }
    rows = []
    for name, f in predictors.items():
        oracle_lambda = min(1.0, max(0.0, covariance(y, f) / variance(f)))
        for mode in ("classical", "unit_weight", "oracle_clipped_weight", "same_sample_fitted_weight"):
            values, weights, variances = [], [], []
            for indices in itertools.combinations(range(len(y)), sample_size):
                ys, fs = [y[index] for index in indices], [f[index] for index in indices]
                if mode == "classical": weight = 0.0
                elif mode == "unit_weight": weight = 1.0
                elif mode == "oracle_clipped_weight": weight = oracle_lambda
                else: weight = min(1.0, max(0.0, covariance(ys, fs) / variance(fs))) if variance(fs) else 0.0
                estimate = mean(ys) + weight * (mean(f) - mean(fs))
                values.append(estimate)
                weights.append(weight)
                variances.append((1 - sample_size / len(y)) * variance([a - weight * b for a, b in zip(y, f)]) / sample_size)
            expected = mean(values)
            actual_variance = mean((value - expected) ** 2 for value in values)
            row = {
                "predictor": name,
                "mode": mode,
                "oracle_clipped_weight": oracle_lambda,
                "mean_weight": mean(weights),
                "expectation": expected,
                "bias": expected - mean(y),
                "variance": actual_variance,
                "mse": mean((value - mean(y)) ** 2 for value in values),
                "frozen_weight_variance_formula_averaged": mean(variances),
            }
            if mode != "same_sample_fitted_weight":
                assert abs(row["bias"]) < 1e-12
                assert math.isclose(actual_variance, mean(variances), abs_tol=1e-12)
            rows.append(row)
    return {"labels": y, "predictors": predictors, "sample_size": sample_size, "number_srs_subsets": math.comb(len(y), sample_size), "oracle_is_diagnostic_not_deployable": True, "cases": rows}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("results") / "exact-checks-2026-10-11-v2.json")
    args = parser.parse_args()
    result = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "python_version": platform.python_version(),
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "method": "Exact finite path/subset enumeration or exact binomial sum; floating-point arithmetic, no Monte Carlo.",
        "seed": None,
        "paid_calls": 0,
        "predictable_batching": predictable_batching(),
        "rare_residual_coverage": rare_residual_coverage(),
        "balanced_rare_residual_coverage": balanced_rare_residual_coverage(),
        "power_tuning": power_tuning(),
        "crossfit_finite_bank": crossfit_finite_bank_check(),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as handle:
        json.dump(result, handle, indent=2)
        handle.write("\n")
    print(args.output)


if __name__ == "__main__":
    main()
