"""Independent rational and enumeration checks for joint region inversion."""
from fractions import Fraction
from math import comb
import unittest

import numpy as np

from joint_exact_replay import joint_interval_table


def rational_table(N1, n1, N2, n2, alpha=Fraction(1, 20)):
    def pmf(N,n,K,k):
        return Fraction(comb(K,k)*comb(N-K,n-k),comb(N,n)) if k <= K and n-k <= N-K else Fraction(0)
    observations = [(x,y) for x in range(n1+1) for y in range(n2+1)]
    laws = {(K,L): [pmf(N1,n1,K,x)*pmf(N2,n2,L,y) for x,y in observations]
            for K in range(N1+1) for L in range(N2+1)}
    suprema = [max(law[i] for law in laws.values()) for i in range(len(observations))]
    lower = np.full((n1+1,n2+1),N1+N2+1)
    upper = np.full_like(lower,-1)
    for (K,L),law in laws.items():
        ratios = [p/m for p,m in zip(law,suprema)]
        excluded = Fraction(0)
        reject = set()
        for ratio in sorted(set(ratios)):
            group = [i for i,r in enumerate(ratios) if r==ratio]
            mass = sum((law[i] for i in group), Fraction(0))
            if excluded+mass <= alpha:
                excluded += mass
                reject.update(group)
            else:
                break
        for i,(x,y) in enumerate(observations):
            if i not in reject:
                lower[x,y]=min(lower[x,y],K+L)
                upper[x,y]=max(upper[x,y],K+L)
    return lower,upper


class JointExactTests(unittest.TestCase):
    def test_projection_matches_independent_rational_enumeration(self):
        # Tiny integer grids with unequal sizes and counts; exact Fraction LR
        # tie groups provide an independent reference implementation.
        for design in [(5,2,6,3),(4,2,4,2)]:
            lower,upper,audit=joint_interval_table(*design)
            expected_lower,expected_upper=rational_table(*design)
            np.testing.assert_array_equal(lower,expected_lower)
            np.testing.assert_array_equal(upper,expected_upper)
            self.assertGreaterEqual(audit['minimum_candidate_region_coverage'], .95-1e-12)
            self.assertGreaterEqual(audit['minimum_candidate_projected_interval_coverage'], .95-1e-12)

    def test_census_and_symmetry(self):
        lower,upper,_=joint_interval_table(4,4,3,3)
        expected=np.add.outer(np.arange(5),np.arange(4))
        np.testing.assert_array_equal(lower,expected)
        np.testing.assert_array_equal(upper,expected)
        lower,upper,_=joint_interval_table(6,2,6,2)
        np.testing.assert_array_equal(lower,lower.T)
        np.testing.assert_array_equal(upper,upper.T)
        np.testing.assert_array_equal(lower,12-upper[::-1,::-1])


if __name__ == '__main__':
    unittest.main()
