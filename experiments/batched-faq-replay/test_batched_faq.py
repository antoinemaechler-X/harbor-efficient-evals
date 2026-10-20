import unittest
import numpy as np

from batched_faq import factor_loss_grad, fit_factors, replay, selection_distribution, update_factors


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.history = np.array([[0., 0., 1., 1.], [0., 1., 1., 1.], [0., 1., 0., 1.]])
        self.U, self.V, self.cov, _ = fit_factors(self.history, rank=2, epochs=100)

    def test_factor_gradients_finite_difference(self):
        _, grad_u, grad_v = factor_loss_grad(self.history, self.U, self.V)
        eps = 1e-5
        for parameter, gradient in ((self.U, grad_u), (self.V, grad_v)):
            for index in np.ndindex(parameter.shape):
                old = parameter[index]
                parameter[index] = old + eps
                plus = factor_loss_grad(self.history, self.U, self.V)[0]
                parameter[index] = old - eps
                minus = factor_loss_grad(self.history, self.U, self.V)[0]
                parameter[index] = old
                self.assertAlmostEqual(gradient[index], (plus - minus) / (2 * eps), places=8)

    def test_selection_support_and_exact_conditional_mean(self):
        means = self.U.mean(axis=0)[None, :]
        p, q = selection_distribution(self.V, means, self.cov[None], 0, 5)
        np.testing.assert_allclose(q.sum(axis=1), 1)
        self.assertGreaterEqual(q.min(), .1 / 4)
        for target in (np.array([0., 1., 0., 1.]), np.ones(4), np.zeros(4)):
            phi = p.mean() + (target - p[0]) / (4 * q[0])
            self.assertAlmostEqual(float(q[0] @ phi), target.mean())

    def test_current_batch_draws_do_not_read_target_outcomes(self):
        _, a = replay(np.zeros(4), np.ones(4), self.U, self.V, self.cov, 10, 5, 30)
        _, b = replay(np.ones(4), np.ones(4), self.U, self.V, self.cov, 10, 5, 30)
        np.testing.assert_array_equal(a["draw_indices"][:, :5], b["draw_indices"][:, :5])

    def test_covariance_update_matches_information_identity(self):
        sigma = np.eye(2)[None, :, :]
        means = np.zeros((1, 2))
        v = self.V[0]
        expected = np.linalg.inv(np.eye(2) + .25 * np.outer(v, v))
        update_factors(self.V, means, sigma, np.array([0]), np.array([1.]))
        np.testing.assert_allclose(sigma[0], expected, atol=1e-12)
        np.testing.assert_allclose(means[0], .5 * expected @ v, atol=1e-12)

    def test_uniform_replay_matches_observed_sample_mean(self):
        target = np.array([0., 1., 0., 1.])
        summary, raw = replay(target, np.ones(4), self.U, self.V, self.cov, 10, 10, 40, uniform=True)
        np.testing.assert_array_equal(raw["phi"], target[raw["draw_indices"]])
        np.testing.assert_allclose(raw["estimates"], target[raw["draw_indices"]].mean(axis=1))
        self.assertLessEqual(summary["mean_distinct_labels"], 4)

    def test_frozen_factors_scheduled_policy_is_batch_invariant(self):
        target = np.array([0., 1., 0., 1.])
        _, sequential = replay(target, np.ones(4), self.U, self.V, self.cov, 10, 1, 40, adapt=False)
        _, batched = replay(target, np.ones(4), self.U, self.V, self.cov, 10, 10, 40, adapt=False, schedule_within_batch=True)
        np.testing.assert_array_equal(sequential["draw_indices"], batched["draw_indices"])
        np.testing.assert_allclose(sequential["phi"], batched["phi"])

    def test_rejects_incomplete_target_support_and_invalid_costs(self):
        for target, costs in ((np.zeros(5), np.ones(5)), (np.zeros(4), np.zeros(4)),
                              (np.zeros(4), np.array([1., 1., -1., 1.]))):
            with self.assertRaises(ValueError):
                replay(target, costs, self.U, self.V, self.cov)


if __name__ == "__main__":
    unittest.main()
