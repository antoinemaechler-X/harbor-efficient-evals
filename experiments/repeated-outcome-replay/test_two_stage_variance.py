import itertools
import unittest

import numpy as np

from analyze import variance_components


class TwoStageVarianceTests(unittest.TestCase):
    def test_exact_nested_sampling_enumeration_with_and_without_prediction(self):
        labels=np.array([[0.,0.,1.],[1.,1.,0.],[1.,0.,1.],[0.,0.,0.]])
        N,M=labels.shape
        means=labels.mean(axis=1);within=labels.var(axis=1,ddof=1)
        for prediction in [np.zeros(N),np.array([.2,.8,.4,.1])]:
            for n,r in [(2,1),(2,2),(4,1),(4,3)]:
                estimates=[]
                for tasks in itertools.combinations(range(N),n):
                    attempt_sets=list(itertools.combinations(range(M),r))
                    for samples in itertools.product(attempt_sets,repeat=n):
                        residuals=[labels[t,list(s)].mean()-prediction[t] for t,s in zip(tasks,samples)]
                        estimates.append(prediction.mean()+np.mean(residuals))
                task,attempt=variance_components(means,within,n,r,M,prediction)
                self.assertAlmostEqual(np.mean(estimates),means.mean())
                self.assertAlmostEqual(np.var(estimates),task+attempt)

    def test_equal_budget_identity_and_finite_bank_counterexample(self):
        means=np.full(6,.5);within=np.full(6,1/3)
        B,N,M=6,6,4
        for n,r in [(6,1),(3,2),(2,3)]:
            task,attempt=variance_components(means,within,n,r,M)
            rearranged=(means.var(ddof=1)-within.mean()/M)/n+within.mean()/B-means.var(ddof=1)/N
            self.assertAlmostEqual(task+attempt,rearranged)
        v_new=sum(variance_components(means,within,6,1,M))
        v_repeat=sum(variance_components(means,within,3,2,M))
        self.assertLess(v_repeat,v_new)  # All recorded task means equal; attempt FPC matters.

    def test_task_census_retains_attempt_uncertainty(self):
        means=np.array([.25,.5,.75]);within=np.array([.25,1/3,.25])
        task,attempt=variance_components(means,within,3,1,4)
        self.assertEqual(task,0)
        self.assertGreater(attempt,0)
        self.assertEqual(sum(variance_components(means,within,3,4,4)),0)


if __name__=='__main__':
    unittest.main()
