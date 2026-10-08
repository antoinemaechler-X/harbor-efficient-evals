"""One-checkpoint, design-based audit estimator for a fixed bank of full runs.

This is a statistical prototype, not a Harbor execution controller. Prediction
and continuation probabilities must be fixed before the audit coin is drawn.
The full label is accessed only where the randomized mask is true.
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np


@dataclass
class AuditResult:
    estimate: np.ndarray
    estimated_variance: np.ndarray
    normal_lower: np.ndarray
    normal_upper: np.ndarray
    hoeffding_lower: np.ndarray
    hoeffding_upper: np.ndarray


def audit_estimate(predictions, probabilities, observed_labels, *, alpha=0.05):
    """Rows are repetitions; NaN labels denote deliberately censored outcomes.

    The normal interval is only an approximation. The Hoeffding interval is
    finite-sample valid conditional on a fixed bank, fixed predictions and
    independent Bernoulli audit coins, using the known [0,1] outcome bound.
    It is intentionally conservative and is NOT an anytime-valid interval.
    """
    from statistics import NormalDist

    pred = np.asarray(predictions, dtype=float)
    prob = np.asarray(probabilities, dtype=float)
    labels = np.atleast_2d(np.asarray(observed_labels, dtype=float))
    if pred.ndim != 1 or prob.shape != pred.shape or labels.shape[1:] != pred.shape:
        raise ValueError('Predictions and probabilities must match the label columns.')
    if not len(pred) or not 0 < alpha < 1:
        raise ValueError('A nonempty bank and alpha in (0,1) are required.')
    if not np.all(np.isfinite(pred) & (pred >= 0) & (pred <= 1)):
        raise ValueError('Predictions must lie in [0,1].')
    if not np.all(np.isfinite(prob) & (prob > 0) & (prob <= 1)):
        raise ValueError('Every outcome must have a positive audit probability.')
    observed = ~np.isnan(labels)
    if not np.all(np.isfinite(labels[observed]) & (labels[observed] >= 0) & (labels[observed] <= 1)):
        raise ValueError('Observed labels must lie in [0,1].')
    if np.any(~observed[:, prob == 1]):
        raise ValueError('An outcome with audit probability one cannot be missing.')
    residual = np.where(observed, labels - pred, 0.0)
    n = len(pred)
    estimate = pred.mean() + np.sum(residual / prob, axis=1) / n
    variance = np.sum((1 - prob) / prob**2 * residual**2, axis=1) / n**2
    normal_radius = NormalDist().inv_cdf(1 - alpha / 2) * np.sqrt(variance)
    residual_bound = np.maximum(pred, 1 - pred)
    ranges = np.where(prob == 1, 0, residual_bound / prob)
    radius = np.sqrt(np.log(2 / alpha) * np.sum(ranges**2) / 2) / n
    return AuditResult(estimate, variance, estimate-normal_radius,
                       estimate+normal_radius, estimate-radius, estimate+radius)


def optimal_probabilities(residual_second_moment, remaining_cost, budget, floor=0.1):
    """Solve min sum(v/pi), s.t. sum(cost*pi)<=budget and floor<=pi<=1.

    This is a static oracle/planning calculation. Input v must be predicted from
    separate or past data in deployment; using held-out labels is leakage.
    """
    v = np.asarray(residual_second_moment, dtype=float)
    cost = np.asarray(remaining_cost, dtype=float)
    if v.shape != cost.shape or v.ndim != 1 or not len(v):
        raise ValueError('Nonempty matching vectors required.')
    if not np.all(np.isfinite(v) & (v >= 0)) or not np.all(np.isfinite(cost) & (cost > 0)):
        raise ValueError('Finite nonnegative moments and positive costs required.')
    if not 0 < floor <= 1 or budget < floor*cost.sum()-1e-12:
        raise ValueError('Budget cannot cover the audit floor.')
    if budget >= cost.sum():
        return np.ones_like(cost)
    score = np.sqrt(v/cost)
    if not np.any(score):
        return np.full_like(cost, floor)
    lower, upper = 0.0, 1.0
    def allocation(scale):
        return np.clip(scale*score, floor, 1.0)
    while np.sum(cost*allocation(upper)) < budget:
        if np.all((score == 0) | (allocation(upper) == 1)):
            return allocation(upper)
        upper *= 2
    for _ in range(80):
        middle=(lower+upper)/2
        if np.sum(cost*allocation(middle)) <= budget:
            lower=middle
        else:
            upper=middle
    return allocation(lower)
