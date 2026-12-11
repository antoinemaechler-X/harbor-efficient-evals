"""Adaptive batch selection with a history belief, and a valid running estimate.

Belief. Each task's difficulty comes from past models (smoothed logit of the
fraction that passed). The new model's ability theta and difficulty slope a
are refit (MAP) after every batch from its own answers so far:
    p_i = sigmoid(theta + a * d_i)
Selection. Each batch is drawn sequentially WITHOUT replacement from the tasks
not yet run, with draw probability proportional to
    (1 - lam) * sqrt(p_i (1 - p_i)) / sum + lam / |remaining|
(a guaranteed random share, so no task gets an extreme weight). Draws within a
batch use the belief from before the batch (their answers arrive together).
Estimate. For draw t (task I_t, draw probability q_t over the set R_t still
unrun before that draw, predictor f = p fixed before the batch):
    Z_t = sum_{already drawn} y + sum_{i in R_t} f_i + (y_{I_t} - f_{I_t}) / q_t
Given the earlier draws, E[Z_t] = bank total exactly (y are fixed numbers;
the only randomness is which task is drawn). This is Raj's (1956) estimator
for sequential sampling without replacement, with a control variate. The
running estimate is a weighted mean of the Z_t with weights 1/V_t fixed before
each draw (V_t = belief-predicted variance of Z_t), and the interval uses the
empirical weighted spread of the Z_t (martingale CLT; cf. adaptively weighted
estimators, Hadad et al. 2021). With every task run it returns the exact mean.

Estimand: the realized mean over the bank for this run.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy import stats

LAM = 0.3
WARMUP = 16        # first draws are uniform, so the ability fit starts from a random sample
NU0 = 5.0          # pseudo-observations of the belief-predicted variance in the interval
P_CLIP = (0.03, 0.97)       # v2 routing clip; always used for the predicted variance (interval safety)
ROUTE_CLIP_V3 = (1e-4, 1 - 1e-4)  # v3: no routing cap; the uniform share already bounds 1/q
PRIOR_THETA_SD = 2.0
PRIOR_A = (1.0, 0.5)  # mean, sd
PRIOR_C = (0.0, 2.0)  # weight on the model's own previous outcome (v3); neutral prior


def sigmoid(x):
    return 1 / (1 + np.exp(-x))


def difficulty(history):
    H = np.asarray(history, dtype=float)
    if H.ndim != 2 or H.shape[0] < 1 or not np.isfinite(H).all() or H.min() < 0 or H.max() > 1:
        raise ValueError("history must be a complete models x tasks matrix in [0, 1]")
    e = (H.sum(axis=0) + 0.5) / (H.shape[0] + 1)
    return np.log(e / (1 - e))


def fit_ability(d, idx, y, iters=30, own=None):
    """MAP fit of p = sigmoid(theta + a d [+ c o]) given outcomes y in [0, 1] on tasks idx.

    o is the model's own previous outcome per task (centered), used only when own is given.
    Returns (theta, a) or (theta, a, c).
    """
    idx = np.asarray(idx, dtype=int)
    cols = [np.ones(len(d)), d] + ([own - own.mean()] if own is not None else [])
    X = np.stack(cols, axis=1)
    mu = np.array([0.0, PRIOR_A[0]] + ([PRIOR_C[0]] if own is not None else []))
    sd = np.array([PRIOR_THETA_SD, PRIOR_A[1]] + ([PRIOR_C[1]] if own is not None else []))
    beta = mu.copy()
    Xs, y = X[idx], np.asarray(y, dtype=float)

    def log_post(b):  # concave; logaddexp keeps it finite for large |z|
        z = Xs @ b
        return float(np.sum(y * z - np.logaddexp(0, z)) - 0.5 * np.sum(((b - mu) / sd) ** 2))

    cur = log_post(beta)
    for _ in range(iters):
        p = sigmoid(Xs @ beta)
        g = Xs.T @ (y - p) - (beta - mu) / sd ** 2
        info = (Xs * (p * (1 - p))[:, None]).T @ Xs + np.diag(sd ** -2.0)
        step = np.linalg.solve(info, g)
        # Backtracking (2026-11-04 fix): a full Newton step can overshoot when the history says
        # "easy" (p near 1, little curvature) but the model keeps failing; seen live with gpt-oss-20b.
        t = 1.0
        while log_post(beta + t * step) < cur - 1e-12 and t > 1e-8:
            t /= 2
        beta = beta + t * step
        cur = log_post(beta)
        if np.abs(t * step).max() < 1e-9:
            break
    return tuple(float(b) for b in beta)


def draw_weights(p, lam=LAM, clip=P_CLIP):
    pc = np.clip(p, *clip)
    s = np.sqrt(pc * (1 - pc))
    return (1 - lam) * s / s.sum() + lam / len(s)


@dataclass
class AdaptiveRun:
    """One adaptive evaluation over a bank of N tasks. Pass lam=1 for uniform random draws (warm-up then has no effect)."""
    d: np.ndarray
    lam: float = LAM
    warmup: int = WARMUP
    nu0: float = NU0
    route_clip: tuple = P_CLIP          # v2 default; v3 uses ROUTE_CLIP_V3
    own: np.ndarray | None = None       # v3: mean of the model's own previous runs per task
    observed: dict = field(default_factory=dict)   # task index -> y
    order: list = field(default_factory=list)      # task indices in draw order
    draws: list = field(default_factory=list)      # dicts: task, q, offset, f, V

    @classmethod
    def from_history(cls, history, lam=LAM, warmup=WARMUP, nu0=NU0):
        return cls(d=difficulty(history), lam=lam, warmup=warmup, nu0=nu0)

    @classmethod
    def v3(cls, other_history, own_history=None, lam=LAM):
        """Frozen v3: difficulty from other models, optional own previous runs, no routing cap."""
        own = None if own_history is None else np.asarray(own_history, dtype=float).reshape(-1, len(other_history[0])).mean(0)
        return cls(d=difficulty(other_history), lam=lam, route_clip=ROUTE_CLIP_V3, own=own)

    @property
    def N(self):
        return len(self.d)

    def belief(self):
        idx = list(self.observed)
        beta = fit_ability(self.d, idx, [self.observed[i] for i in idx], own=self.own)
        z = beta[0] + beta[1] * self.d
        if self.own is not None:
            z = z + beta[2] * (self.own - self.own.mean())
        return sigmoid(z), beta[0], beta[1]

    def plan_batch(self, k, rng):
        """Draw up to k unrun tasks. Returns the draw records; outcomes come later via record()."""
        p, _, _ = self.belief()
        rem = np.array([i for i in range(self.N) if i not in self.observed], dtype=int)
        w = np.zeros(self.N)
        lam = 1.0 if len(self.observed) < self.warmup else self.lam
        w[rem] = draw_weights(p[rem], lam, self.route_clip)
        pc = np.clip(p, *P_CLIP)
        v = pc * (1 - pc)
        plan, chosen = [], []
        for _ in range(min(k, len(rem))):
            total = w.sum()
            prob = w / total
            j = int(rng.choice(self.N, p=prob))
            live = w > 0
            plan.append({"task": j, "q": float(prob[j]), "f": float(p[j]),
                         "pred_sum": float(p[live].sum()),            # sum over R_t of f
                         "V": float(max(np.sum(v[live] / prob[live]), 1e-9)),
                         "earlier": list(chosen)})
            chosen.append(j)
            w[j] = 0.0
        return plan

    def record(self, plan, outcomes):
        """outcomes: {task index: y} for every task in plan."""
        known_before = sum(self.observed.values())
        for item in plan:
            drawn_y = known_before + sum(outcomes[e] for e in item["earlier"])
            Z = drawn_y + item["pred_sum"] + (outcomes[item["task"]] - item["f"]) / item["q"]
            self.draws.append({**item, "Z": float(Z), "y": float(outcomes[item["task"]])})
        for item in plan:
            self.observed[item["task"]] = float(outcomes[item["task"]])
            self.order.append(item["task"])

    def estimate(self, level=0.95):
        """(estimate of bank mean, half-width)."""
        n = len(self.observed)
        if n == self.N:
            return float(np.mean(list(self.observed.values()))), 0.0
        Z = np.array([x["Z"] for x in self.draws])
        w = 1 / np.array([x["V"] for x in self.draws])
        T = float(np.sum(w * Z) / w.sum())
        if len(Z) < 2:
            return T / self.N, float("inf")
        k = len(Z)
        V = np.array([x["V"] for x in self.draws])
        var_emp = float(np.sum(w ** 2 * (Z - T) ** 2) / w.sum() ** 2) * k / (k - 1)
        var_pred = float(np.sum(w ** 2 * V) / w.sum() ** 2)
        var = (self.nu0 * var_pred + (k - 1) * var_emp) / (self.nu0 + k - 1)
        hw = float(stats.t.ppf(0.5 + level / 2, k - 1 + self.nu0) * np.sqrt(var))
        return T / self.N, hw / self.N
