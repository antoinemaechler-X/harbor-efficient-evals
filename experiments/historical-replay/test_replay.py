"""Exact design checks, including finite-population correction and honest tuning."""
import itertools
import unittest

import numpy as np

from replay import allocate, exact_variance, historical_design, normal_and_serfling, scenario_history


class ReplayTests(unittest.TestCase):
    def test_exact_srs_control_variate_mean_and_variance(self):
        y = np.array([0., 1., 0., 1., 1.])
        f = np.array([.1, .8, .3, .4, .9])
        lam = .7
        estimates = np.array([lam*f.mean() + (y[list(s)]-lam*f[list(s)]).mean()
                              for s in itertools.combinations(range(5), 2)])
        self.assertAlmostEqual(estimates.mean(), y.mean())
        self.assertAlmostEqual(estimates.var(), exact_variance(y-lam*f, [np.arange(5)], [2]))
        # Removing the FPC would inflate this by 1/(1-2/5).
        self.assertAlmostEqual(estimates.var(), np.var(y-lam*f, ddof=1)/2 * .6)

    def test_exact_stratified_correction(self):
        y = np.array([0., 1., 0., 1., 1., 0., 1.])
        f = np.array([.1, .3, .6, .4, .9, .2, .8])
        strata = [np.arange(3), np.arange(3, 7)]
        choices = [list(itertools.combinations(h, 2)) for h in strata]
        values = []
        for selections in itertools.product(*choices):
            values.append(.8*f.mean() + sum(len(h)/7*(y[list(s)]-.8*f[list(s)]).mean()
                                             for h, s in zip(strata, selections)))
        self.assertAlmostEqual(np.mean(values), y.mean())
        self.assertAlmostEqual(np.var(values), exact_variance(y-.8*f, strata, [2, 2]))

    def test_census_has_no_sampling_uncertainty(self):
        y = np.array([1., 0., 1., 0.])
        f = np.array([.1, .5, .8, 1.])
        permutations = [np.array([[0, 2, 1, 3], [3, 2, 1, 0]])]
        estimates, normal, serfling, cost = normal_and_serfling(
            y, f, .4, np.array([1., 2., 3., 4.]), [np.arange(4)], [4], permutations)
        np.testing.assert_allclose(estimates, y.mean())
        np.testing.assert_array_equal(normal, 0)
        np.testing.assert_array_equal(cost, 10)
        self.assertEqual(serfling, 0)

    def test_history_and_provider_exclusion(self):
        bank = dict(models=['a1','a2','b','c'], groups=['A','A','B','C'])
        self.assertEqual(scenario_history(bank, 0, 'leave_provider_out'), [2,3])
        self.assertEqual(scenario_history(bank, 0, 'leave_model_out'), [1,2,3])
        history = np.arange(30).reshape(10,3) % 2
        f, lam, strata, variance = historical_design(history)
        np.testing.assert_allclose(f, history.mean(axis=1))
        self.assertGreaterEqual(lam, 0)
        self.assertLessEqual(lam, 1)
        self.assertEqual(sorted(np.concatenate(strata)), list(range(10)))
        self.assertTrue(np.all(variance > 0))
        # A uniform historical predictor has no useful variation.
        self.assertEqual(historical_design(np.ones((10,3)))[1], 0)

    def test_allocations_exhaust_budget_and_respect_census(self):
        sizes = np.array([3, 5, 6, 8, 11])
        for budget in range(10, int(sizes.sum())+1):
            allocation = allocate(sizes, budget, np.array([.001,.2,.9,.3,.02]))
            self.assertEqual(allocation.sum(), budget)
            self.assertTrue(np.all(allocation >= 2))
            self.assertTrue(np.all(allocation <= sizes))
        guarded = allocate(np.repeat(100,5), 100, np.array([.001,.001,.9,.8,.2]), proportional_floor=.5)
        self.assertEqual(guarded.sum(), 100)
        self.assertTrue(np.all(guarded >= 10))


if __name__ == '__main__':
    unittest.main()
