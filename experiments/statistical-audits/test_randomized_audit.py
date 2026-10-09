"""Exact checks of estimator properties, rather than empirical claims."""
import itertools
from math import comb
import unittest
import numpy as np
from randomized_audit import audit_estimate, optimal_probabilities
from exact_binary_audit import hypergeometric_interval, stratified_interval


class AuditTests(unittest.TestCase):
    def test_hypergeometric_coverage_by_exhaustive_small_populations(self):
        for N in range(1, 13):
            for n in range(N+1):
                for K in range(N+1):
                    noncoverage=0.0
                    for k in range(max(0,n-(N-K)), min(n,K)+1):
                        lo,hi=hypergeometric_interval(N,n,k)
                        if not lo <= K <= hi:
                            noncoverage += comb(K,k)*comb(N-K,n-k)/comb(N,n)
                    self.assertLessEqual(noncoverage, .05+1e-12)

    def test_exact_interval_census_and_no_observations(self):
        lo,hi=stratified_interval([0,0,1], [0,1,1])
        self.assertAlmostEqual(lo[0],2/3)
        self.assertAlmostEqual(hi[0],2/3)
        lo,hi=stratified_interval([0,0,1], [np.nan,np.nan,np.nan])
        self.assertEqual(lo[0],0)
        self.assertEqual(hi[0],1)

    def test_exact_unbiasedness_and_variance_under_bad_predictions(self):
        y=np.array([1.,0.,1.]); p=np.array([.01,.99,.15]); q=np.array([.2,.4,.8])
        estimates=[]; variances=[]; masses=[]
        for bits in itertools.product([False,True],repeat=3):
            mask=np.array(bits)
            result=audit_estimate(p,q,np.where(mask,y,np.nan))
            estimates.append(result.estimate[0]);variances.append(result.estimated_variance[0])
            masses.append(np.prod(np.where(mask,q,1-q)))
        estimates=np.array(estimates);masses=np.array(masses)
        true_variance=np.sum((1/q-1)*(y-p)**2)/len(y)**2
        self.assertAlmostEqual(float(masses@estimates),float(y.mean()))
        self.assertAlmostEqual(float(masses@((estimates-y.mean())**2)),float(true_variance))
        self.assertAlmostEqual(float(masses@np.array(variances)),float(true_variance))

    def test_census_and_missingness(self):
        result=audit_estimate([.1,.9],[1,1],[0,1])
        self.assertEqual(result.estimate[0],.5)
        self.assertEqual(result.estimated_variance[0],0)
        self.assertEqual(result.hoeffding_lower[0],.5)
        with self.assertRaises(ValueError): audit_estimate([.1],[0],[np.nan])
        with self.assertRaises(ValueError): audit_estimate([.1],[1],[np.nan])

    def test_cost_allocation(self):
        v=np.array([.01,.25,.1]);c=np.array([1.,4.,2.]);budget=2.5
        p=optimal_probabilities(v,c,budget,floor=.1)
        self.assertAlmostEqual(float(c@p),budget,places=10)
        self.assertTrue(np.all((p>=.1)&(p<=1)))
        self.assertTrue(np.allclose(p/np.sqrt(v/c), (p/np.sqrt(v/c))[0]))


if __name__=='__main__': unittest.main()
