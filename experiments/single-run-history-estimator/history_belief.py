"""Estimate a new model's full-bank score from a random subset of tasks, using
single-run outcomes of past models on the same bank as a prior ("belief").

Inputs a dataset owner provides: a models x tasks matrix of past outcomes in
[0, 1] (one run per cell is enough). Inputs from the new run: outcomes on a
uniform random subset of tasks drawn WITHOUT replacement.

Belief built from history only (never from the target):
  g_i            per-task prediction = mean of past models' outcomes on task i
  beta_prior     weight on g, from leave-one-past-model-out regressions
  s2_prior[m]    residual variance each method should expect (planner + variance prior)

Estimator (finite-population regression / GREG form):
  est = mean_s(y) + beta * (mean_N(g) - mean_s(g))
  beta = 0 (plain), 1 (difference), beta_prior (history), or beta_prior shrunk
  toward the target's own sample slope (shrunk; primary method, declared in
  advance of the replay).
Variance: (1 - n/N) * s2 / n, where s2 blends the sample residual variance
with the history-predicted one (nu0 pseudo-observations), so an all-pass
sample cannot yield a zero-width interval. Estimated-slope methods get the
Lavenberg-Welch inflation (n-2)/(n-3).

Estimand: the target's realized mean over the full bank for this run, not its
expected score under fresh attempts. Intervals are fixed-n (CLT, t quantile);
they are not anytime-valid confidence sequences.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy import stats

METHODS = ("plain", "difference", "reg_history", "reg_shrunk")
ESTIMATED_SLOPE = {"reg_shrunk"}
BETA_CLIP = (0.0, 1.5)


@dataclass
class Belief:
    g: np.ndarray
    n_models: int
    beta_prior: float
    beta_prior_var: float
    s2_prior: dict = field(default_factory=dict)

    @property
    def N(self):
        return len(self.g)


def _slope(y, g):
    vg = g.var()
    return 0.0 if vg <= 1e-12 else float(np.mean((y - y.mean()) * (g - g.mean())) / vg)


def build_belief(history, min_beta_var=0.01):
    """history: past models x tasks array in [0, 1], complete (no NaN)."""
    H = np.asarray(history, dtype=float)
    if H.ndim != 2 or H.shape[0] < 2 or not np.isfinite(H).all() or H.min() < 0 or H.max() > 1:
        raise ValueError("history must be a complete (models>=2) x tasks matrix in [0, 1]")
    m = H.shape[0]
    g = H.mean(axis=0)
    slopes, s2 = [], {k: [] for k in METHODS}
    for k in range(m):
        yk, gk = H[k], np.delete(H, k, axis=0).mean(axis=0)
        slopes.append(np.clip(_slope(yk, gk), *BETA_CLIP))
    beta = float(np.mean(slopes))
    beta_var = max(float(np.var(slopes, ddof=1)), min_beta_var)
    for k in range(m):
        yk, gk = H[k], np.delete(H, k, axis=0).mean(axis=0)
        s2["plain"].append(yk.var(ddof=1))
        s2["difference"].append((yk - gk).var(ddof=1))
        r = yk - beta * gk
        s2["reg_history"].append(r.var(ddof=1))
        s2["reg_shrunk"].append(r.var(ddof=1))
    return Belief(g=g, n_models=m, beta_prior=beta, beta_prior_var=beta_var,
                  s2_prior={k: float(np.mean(v)) for k, v in s2.items()})


def _rowvar(x, ddof=1):
    return x.var(axis=-1, ddof=ddof)


def estimate(belief, idx, y_s, method, level=0.95, nu0=5.0):
    """Vectorized over rows: idx, y_s have shape (R, n) (or (n,)).

    Returns (estimate, half_width, beta) arrays of shape (R,).
    """
    idx = np.atleast_2d(idx)
    y_s = np.atleast_2d(np.asarray(y_s, dtype=float))
    R, n = y_s.shape
    N = belief.N
    g_s = belief.g[idx]
    gbar_N = belief.g.mean()
    ybar, gbar = y_s.mean(1), g_s.mean(1)
    if method == "plain":
        beta = np.zeros(R)
    elif method == "difference":
        beta = np.ones(R)
    elif method == "reg_history":
        beta = np.full(R, belief.beta_prior)
    elif method == "reg_shrunk":
        vg = _rowvar(g_s, ddof=0)
        cov = ((y_s - ybar[:, None]) * (g_s - gbar[:, None])).mean(1)
        ok = vg > 1e-12
        b_hat = np.where(ok, cov / np.where(ok, vg, 1), belief.beta_prior)
        # sampling variance of the sample slope, using the history residual variance
        v_hat = np.where(ok, belief.s2_prior["reg_shrunk"] / (n * np.where(ok, vg, 1)), np.inf)
        w = (1 / belief.beta_prior_var) / (1 / belief.beta_prior_var + 1 / v_hat)
        beta = np.clip(w * belief.beta_prior + (1 - w) * b_hat, *BETA_CLIP)
    else:
        raise ValueError(method)
    est = ybar + beta * (gbar_N - gbar)
    if n >= N:
        return est, np.zeros(R), beta
    resid = y_s - beta[:, None] * g_s
    s2_sample = _rowvar(resid, ddof=1) if n > 1 else np.zeros(R)
    s2 = (nu0 * belief.s2_prior[method] + (n - 1) * s2_sample) / (nu0 + n - 1)
    var = (1 - n / N) * s2 / n
    if method in ESTIMATED_SLOPE and n > 3:
        var *= (n - 2) / (n - 3)
    df = n - 1 + nu0 - (1 if method in ESTIMATED_SLOPE else 0)
    hw = stats.t.ppf(0.5 + level / 2, df) * np.sqrt(var)
    return est, hw, beta


def expected_half_width(belief, n, method="reg_shrunk", level=0.95, nu0=5.0):
    """Half-width expected from history alone if n tasks are run (same units as outcomes)."""
    N, s2 = belief.N, belief.s2_prior[method]
    if n >= N:
        return 0.0
    df = n - 1 + nu0 - (1 if method in ESTIMATED_SLOPE else 0)
    infl = (n - 2) / (n - 3) if method in ESTIMATED_SLOPE and n > 3 else 1.0
    return float(stats.t.ppf(0.5 + level / 2, df) * np.sqrt(infl * (1 - n / N) * s2 / n))


def plan(belief, half_width, method="reg_shrunk", level=0.95, nu0=5.0):
    """Tasks needed so the expected half-width is <= half_width (same units as outcomes)."""
    for n in range(2, belief.N + 1):
        if expected_half_width(belief, n, method, level, nu0) <= half_width:
            return n
    return belief.N
