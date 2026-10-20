"""Design checks for the larger agentic bank comparison (no downloads)."""
import csv
import itertools
from pathlib import Path
import tempfile
import unittest

import numpy as np
import run_replay as experiment


class ReplayDesignTests(unittest.TestCase):
    def test_unknowns_remain_missing_and_population_is_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'labels.csv'
            with path.open('w', newline='') as stream:
                writer = csv.writer(stream)
                writer.writerow(['task_id', 'a', 'b', 'c'])
                writer.writerows([[f't{i}', i % 2, 0, 1] for i in range(500)])
                writer.writerow(['unknown', '', 1, 0])
            ids, names, matrix = experiment.load_matrix(path)
            self.assertTrue(np.isnan(matrix[-1, 0]))
            kept, bank, excluded = experiment.common_bank(ids, names, matrix, names)
            self.assertEqual((len(kept), bank.shape, excluded), (500, (500, 3), ['unknown']))

    def test_chronology_excludes_same_day_future_and_conflicting_metadata(self):
        names = ['20240101_a', '20240101_b', '20240201_conflict', '20240301_target', '20240401_future']
        excluded = ['20240201_conflict']
        self.assertEqual(experiment.history_indices(names, 3, 'earlier_submissions_only', excluded), [0, 1])
        self.assertEqual(experiment.history_indices(names, 2, 'earlier_submissions_only', excluded), [])
        self.assertEqual(experiment.history_indices(names, 0, 'earlier_submissions_only', excluded), [])
        self.assertEqual(experiment.history_indices(names, 3, 'leave_condition_out', excluded), [0, 1, 2, 4])

    def test_exact_variance_matches_enumerated_estimators_and_census(self):
        y = np.array([0, 0, 1, 0, 1, 1.])
        f = np.array([.1, .3, .4, .2, .5, .8])
        n = 3
        estimates = [f.mean() + (y-f)[list(s)].mean() for s in itertools.combinations(range(len(y)), n)]
        self.assertAlmostEqual(np.mean(estimates), y.mean())
        self.assertAlmostEqual(np.var(estimates), experiment.srs_variance(y, f, n))
        self.assertEqual(experiment.srs_variance(y, f, len(y)), 0)

    def test_random_subbank_size_does_not_change_expected_residual_variance(self):
        y = np.array([0, 1, 0, 1, 1, 0.])
        f = np.array([.1, .7, .2, .8, .4, .3])
        m, n, N = 4, 2, len(y)
        variances = [experiment.srs_variance(y[list(s)], f[list(s)], n)
                     for s in itertools.combinations(range(N), m)]
        expected_ratio = (1-n/m)/(1-n/N)
        self.assertAlmostEqual(np.mean(variances)/experiment.srs_variance(y, f, n), expected_ratio)

    def test_heldout_labels_do_not_affect_predictor_or_preplanned_draws(self):
        rng = np.random.default_rng(40)
        matrix = rng.integers(0, 2, size=(30, 4)).astype(float)
        names = ['20240101_a', '20240201_b', '20240301_c', '20240401_target']
        history = experiment.history_indices(names, 3, 'leave_condition_out')
        altered = matrix.copy()
        altered[:, 3] = 1-altered[:, 3]
        f, lam, _, _ = experiment.historical_design(matrix[:, history])
        f2, lam2, _, _ = experiment.historical_design(altered[:, history])
        np.testing.assert_array_equal(f, f2)
        self.assertEqual(lam, lam2)
        U, V, cov, _ = experiment.fit_factors(matrix[:, history].T, rank=2, epochs=20)
        args = dict(costs=np.ones(30), U=U, V=V, prior_covariance=cov,
                    budget=6, batch_size=6, repetitions=8, seed=5)
        # Positional arguments match the shared helper's public interface.
        _, raw1 = experiment.faq_replay(matrix[:, 3], args.pop('costs'), args.pop('U'),
                                        args.pop('V'), args.pop('prior_covariance'), **args)
        _, raw2 = experiment.faq_replay(altered[:, 3], np.ones(30), U, V, cov, **args)
        np.testing.assert_array_equal(raw1['draw_indices'], raw2['draw_indices'])


if __name__ == '__main__':
    unittest.main()
