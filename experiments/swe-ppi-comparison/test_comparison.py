"""Exact small-bank checks for fixed, plug-in and draw-fold corrections."""
import itertools
from pathlib import Path
import tempfile
import unittest

import numpy as np

import run_comparison as comparison


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.y = np.array([0., 1., 0.])
        self.f = np.array([.1, .4, .9])
        self.indices = np.array(list(itertools.product(range(3), repeat=4)))

    def test_exact_fixed_coefficient_unbiasedness_and_variance(self):
        for lam in (0., .35, 1.):
            result = comparison.evaluate_draws(self.y, self.f, self.indices, "history", lam)
            variance = np.var(self.y-lam*self.f)/4
            self.assertAlmostEqual(result["estimate"].mean(), self.y.mean(), places=14)
            self.assertAlmostEqual(result["estimate"].var(), variance, places=14)
            self.assertAlmostEqual(result["variance_estimate"].mean(), variance, places=14)

    def test_exact_crossfit_unbiased_for_every_binary_bank_with_duplicates(self):
        maximum_variance_discrepancy = 0.
        for labels in itertools.product((0., 1.), repeat=3):
            y = np.array(labels)
            result = comparison.evaluate_draws(y, self.f, self.indices, "crossfit")
            self.assertAlmostEqual(result["estimate"].mean(), y.mean(), places=14)
            self.assertTrue(np.all((result["lambda_mean"] >= 0) & (result["lambda_mean"] <= 1)))
            maximum_variance_discrepancy = max(maximum_variance_discrepancy, abs(result["variance_estimate"].mean()-result["estimate"].var()))
            coverage = ((result["robust_lower"] <= y.mean()) & (y.mean() <= result["robust_upper"])).mean()
            self.assertGreaterEqual(coverage, .95-1e-14)
        self.assertGreater(maximum_variance_discrepancy, 1e-4)
        self.assertTrue(np.any(np.array([len(set(row)) for row in self.indices]) == 1))

    def test_plugin_finite_bias_is_not_accidentally_claimed_zero(self):
        biases = []
        for labels in itertools.product((0., 1.), repeat=3):
            y = np.array(labels)
            result = comparison.evaluate_draws(y, self.f, self.indices, "plugin")
            biases.append(abs(result["estimate"].mean()-y.mean()))
            self.assertGreaterEqual(np.mean((result["robust_lower"] <= y.mean()) & (y.mean() <= result["robust_upper"])), .95-1e-14)
        self.assertGreater(max(biases), 1e-3)

    def test_crossfit_coefficient_reads_only_opposite_fold(self):
        indices = np.array([[0, 0, 1, 2]])
        original = comparison.evaluate_draws(self.y, self.f, indices, "crossfit")
        changed_y = self.y.copy()
        changed_y[0] = 1
        changed = comparison.evaluate_draws(changed_y, self.f, indices, "crossfit")
        np.testing.assert_array_equal(original["lambda_first_fold"], changed["lambda_first_fold"])
        # Labels assigned to the same task in both folds can repeat. This is
        # dependence of the stored values, not dependence of the random draws.

    def test_draw_mapping_matches_earlier_cumulative_probabilities(self):
        uniforms = np.random.default_rng(20261012).random((20, 400))
        cdf = np.cumsum(np.full((20, 2294), 1/2294), axis=1)
        cdf[:, -1] = 1.
        expected = np.stack([np.sum(cdf < uniforms[:, t, None], axis=1) for t in range(400)], axis=1)
        np.testing.assert_array_equal(comparison.uniform_indices(uniforms, 2294), expected)

    def test_constant_predictor_and_zero_lambda_recover_sample_mean(self):
        for mode in ("unit", "history", "plugin", "crossfit"):
            result = comparison.evaluate_draws(self.y, np.full(3, .6), self.indices, mode, 0.)
            np.testing.assert_allclose(result["estimate"], self.y[self.indices].mean(axis=1), atol=1e-15)
            if mode in ("plugin", "crossfit"):
                np.testing.assert_array_equal(result["lambda_mean"], np.zeros(len(self.indices)))

    def test_odd_budget_crossfit_retains_every_observation(self):
        indices = np.array(list(itertools.product(range(3), repeat=5)))
        result = comparison.evaluate_draws(self.y, self.f, indices, "crossfit")
        self.assertAlmostEqual(result["estimate"].mean(), self.y.mean(), places=14)
        first = comparison.clipped_slope(self.y[indices[:, 2:]], self.f[indices[:, 2:]])
        second = comparison.clipped_slope(self.y[indices[:, :2]], self.f[indices[:, :2]])
        np.testing.assert_allclose(result["lambda_mean"], (2*first+3*second)/5, atol=1e-15)

    def test_history_tuning_is_nested_and_external(self):
        history = np.array([[0., 0., 1., 1.], [0., 1., 0., 1.], [1., 0., 1., 1.]])
        f, lam = comparison.frozen_history(history)
        np.testing.assert_array_equal(f, history.mean(axis=0))
        pseudo = np.stack([np.delete(history, i, axis=0).mean(axis=0) for i in range(3)])
        centered_y = history-history.mean(axis=1, keepdims=True)
        centered_f = pseudo-pseudo.mean(axis=1, keepdims=True)
        expected = np.clip(np.sum(centered_y*centered_f)/np.sum(centered_f**2), 0, 1)
        self.assertEqual(lam, expected)

    def test_invalid_inputs_and_write_once(self):
        for y, f, indices in ((self.y[:-1], self.f, self.indices),
                              (self.y, self.f+2, self.indices),
                              (self.y, self.f, self.indices.astype(float))):
            with self.assertRaises(ValueError):
                comparison.evaluate_draws(y, f, indices, "unit")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"result.json"
            comparison.write_json(path, {"status": "complete"})
            with self.assertRaises(FileExistsError):
                comparison.write_json(path, {"status": "replacement"})


if __name__ == "__main__":
    unittest.main()
