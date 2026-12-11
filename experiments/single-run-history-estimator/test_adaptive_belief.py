import itertools
import unittest

import numpy as np

from adaptive_belief import AdaptiveRun, fit_ability, sigmoid


def exact_mean_Z(run_factory, y, k, n_batches):
    """Enumerate every draw sequence (with its probability) and return E[mean of Z_t] per draw index."""
    out = []

    def rec(run, prob, depth):
        if depth == n_batches:
            out.append((prob, [d["Z"] for d in run.draws]))
            return
        p, _, _ = run.belief()
        # enumerate ordered draws of k tasks from remaining, using the same weights as plan_batch
        from adaptive_belief import draw_weights, P_CLIP
        rem = [i for i in range(run.N) if i not in run.observed]
        base = dict(zip(rem, draw_weights(p[rem], run.lam)))
        for seq in itertools.permutations(rem, k):
            pr, plan, left = 1.0, [], list(rem)
            pc = np.clip(p, *P_CLIP)
            for j in seq:
                tot = sum(base[i] for i in left)
                q = base[j] / tot
                probs = np.array([base[i] / tot for i in left])
                plan.append({"task": j, "q": q, "f": float(p[j]), "pred_sum": float(p[left].sum()),
                             "V": float(np.sum(pc[left] * (1 - pc[left]) / probs)),
                             "earlier": [s for s in seq[:seq.index(j)]]})
                pr *= q
                left.remove(j)
            child = AdaptiveRun(d=run.d.copy(), lam=run.lam, observed=dict(run.observed),
                                order=list(run.order), draws=list(run.draws))
            child.record(plan, {j: y[j] for j in seq})
            rec(child, prob * pr, depth + 1)

    rec(run_factory(), 1.0, 0)
    probs = np.array([p for p, _ in out])
    Z = np.array([z for _, z in out])
    return probs.sum(), (probs[:, None] * Z).sum(0)


class AdaptiveTests(unittest.TestCase):
    def test_each_Z_is_exactly_unbiased_for_the_total(self):
        rng = np.random.default_rng(3)
        H = (rng.random((4, 6)) < rng.random(6)).astype(float)
        y = np.array([1, 0, 1, 1, 0, 0.5])
        total_prob, EZ = exact_mean_Z(lambda: AdaptiveRun.from_history(H), y, k=2, n_batches=2)
        self.assertAlmostEqual(total_prob, 1.0)
        np.testing.assert_allclose(EZ, y.sum(), atol=1e-10)

    def test_full_bank_is_exact(self):
        rng = np.random.default_rng(0)
        H = (rng.random((5, 30)) < 0.6).astype(float)
        y = (rng.random(30) < 0.7).astype(float)
        run = AdaptiveRun.from_history(H)
        while len(run.observed) < 30:
            plan = run.plan_batch(8, rng)
            run.record(plan, {d["task"]: y[d["task"]] for d in plan})
        est, hw = run.estimate()
        self.assertAlmostEqual(est, y.mean())
        self.assertEqual(hw, 0)
        self.assertEqual(sorted(run.order), list(range(30)))

    def test_ability_fit_tracks_level(self):
        d = np.linspace(-3, 3, 200)
        y = (sigmoid(1.0 + d) > 0.5).astype(float)
        th, a = fit_ability(d, np.arange(200), y)
        self.assertGreater(th, 0)
        th0, a0 = fit_ability(d, [], [])
        self.assertEqual((th0, a0), (0.0, 1.0))

    def test_ability_fit_converges_for_a_model_much_weaker_than_history(self):
        # Regression (2026-11-04, gpt-oss-20b live): undamped Newton went to theta ~ 100+ here.
        rng = np.random.default_rng(0)
        d = np.concatenate([np.full(40, 2.8), rng.uniform(-1, 2.8, 8)])   # history: nearly all easy
        y = np.zeros(48); y[:9] = 1                                        # the new model fails most
        th, a = fit_ability(d, np.arange(48), y)
        p = sigmoid(th + a * d)
        grad = np.array([np.sum(y - p) - th / 4, np.sum((y - p) * d) - (a - 1) / 0.25])
        self.assertLess(abs(th), 10)
        self.assertLess(np.abs(grad).max(), 1e-6)

    def test_uniform_mode_draws_equal_probabilities(self):
        run = AdaptiveRun.from_history(np.eye(5), lam=1.0)
        plan = run.plan_batch(1, np.random.default_rng(0))
        self.assertAlmostEqual(plan[0]["q"], 1 / 5)


class V3Tests(unittest.TestCase):
    def test_v3_with_own_history_is_exactly_unbiased(self):
        rng = np.random.default_rng(5)
        H = (rng.random((4, 6)) < rng.random(6)).astype(float)
        own = np.array([[1, 0, 1, 1, 0, 1.]])
        y = np.array([1, 0, 1, 0, 0, 1.0])
        total_prob, EZ = exact_mean_Z(lambda: AdaptiveRun.v3(H, own), y, k=2, n_batches=2)
        self.assertAlmostEqual(total_prob, 1.0)
        np.testing.assert_allclose(EZ, y.sum(), atol=1e-10)

    def test_v3_routes_away_from_near_certain_tasks(self):
        d = np.r_[np.full(50, 4.0), np.full(10, 0.0)]  # 50 easy, 10 borderline
        run = AdaptiveRun(d=d, route_clip=(1e-4, 1 - 1e-4), warmup=0)
        run.observed = {i: 1.0 for i in range(40)}  # strong model so far
        plan = run.plan_batch(1, np.random.default_rng(0))
        from adaptive_belief import draw_weights
        p, _, _ = run.belief()
        rem = list(range(40, 60))
        w = draw_weights(p[rem], run.lam, run.route_clip)
        self.assertGreater(w[-1], 3 * w[0])  # borderline tasks favored over easy ones

    def test_own_history_raises_weight_on_previously_failed(self):
        d = np.zeros(40)
        own = np.r_[np.ones(30), np.zeros(10)]
        y = {i: (1.0 if own[i] else float(i % 2)) for i in range(0, 40, 2)}
        beta = fit_ability(d, list(y), list(y.values()), own=own)
        self.assertGreater(beta[2], 0.5)


if __name__ == "__main__":
    unittest.main()
