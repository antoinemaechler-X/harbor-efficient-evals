"""Exhaustive finite-bank checks for the historical partition interval design."""
import itertools
import math
import unittest

import numpy as np

from exact_partition_replay import exact_bounds, partition_history
from replay import allocate, historical_design


class ExactPartitionTests(unittest.TestCase):
    def test_joint_stratified_coverage_by_exact_enumeration(self):
        # Enumerate all unknown stratum success counts and all sample-count
        # outcomes, weighted by the actual two independent hypergeom laws.
        sizes, counts = [5, 6], [2, 3]
        possibilities = np.array(list(itertools.product(range(3), range(4))))
        lower, upper = exact_bounds(11, sizes, counts, possibilities)
        for true_counts in itertools.product(range(6), range(7)):
            probability = np.ones(len(possibilities))
            for h, (N, n, K) in enumerate(zip(sizes, counts, true_counts)):
                probability *= [math.comb(K, k)*math.comb(N-K, n-k)/math.comb(N, n)
                                if k <= K and n-k <= N-K else 0 for k in possibilities[:, h]]
            truth = sum(true_counts)/11
            coverage = probability[(lower <= truth+1e-12) & (truth <= upper+1e-12)].sum()
            self.assertGreaterEqual(coverage, .95-1e-12)

    def test_census_interval_and_partition_size_weighting(self):
        # Unequal sizes: summing count bounds is not averaging stratum means.
        lower, upper = exact_bounds(11, [5, 6], [5, 6], np.array([[1, 5], [4, 0]]))
        np.testing.assert_allclose(lower, [6/11, 4/11])
        np.testing.assert_array_equal(lower, upper)

    def test_history_partition_and_guarded_allocation(self):
        history = np.arange(93).reshape(31, 3) % 2
        for h in (2, 3, 5):
            groups, proxy = partition_history(history, h)
            self.assertEqual(sorted(np.concatenate(groups)), list(range(31)))
            self.assertLessEqual(max(map(len, groups))-min(map(len, groups)), 1)
            for budget in range(10, 32):
                counts = allocate([len(g) for g in groups], budget, proxy, .5)
                self.assertEqual(counts.sum(), budget)
                self.assertTrue(np.all(counts >= 2))
                self.assertTrue(np.all(counts <= np.array([len(g) for g in groups])))
        # Five groups exactly reproduce the existing historical design policy.
        groups, proxy = partition_history(history, 5)
        _, _, previous_groups, previous_proxy = historical_design(history)
        for a, b in zip(groups, previous_groups):
            np.testing.assert_array_equal(a, b)
        np.testing.assert_allclose(proxy, previous_proxy)
        ties, _ = partition_history(np.ones((11, 3)), 2)
        np.testing.assert_array_equal(ties[0], np.arange(6))
        np.testing.assert_array_equal(ties[1], np.arange(6, 11))


if __name__ == '__main__':
    unittest.main()
