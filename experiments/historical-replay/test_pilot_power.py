import itertools
import unittest

import numpy as np

from pilot_power_replay import pilot_estimate


class HonestPilotTests(unittest.TestCase):
    def test_every_pilot_has_conditionally_unbiased_remaining_estimator(self):
        y=np.array([1.,0.,0.,1.,1.,0.,1.])
        f=np.array([.1,.3,.2,.9,.8,.7,.6])
        for pilot in itertools.combinations(range(7),2):
            remaining=sorted(set(range(7))-set(pilot))
            permutations=[]
            for audit in itertools.combinations(remaining,2):
                tail=sorted(set(remaining)-set(audit))
                permutations.append([*pilot,*audit,*tail])
            estimates,variances,lam=pilot_estimate(y,f,np.array(permutations),2,4)
            self.assertAlmostEqual(estimates.mean(),y.mean())
            # The conditional sample-variance estimator is unbiased too.
            self.assertAlmostEqual(variances.mean(),estimates.var())
            self.assertTrue(np.all((0<=lam)&(lam<=1)))

    def test_census_retains_all_labels(self):
        y=np.array([0.,1.,1.,0.]);f=np.array([.1,.5,.9,.7])
        estimate,variance,_=pilot_estimate(y,f,np.array([[0,1,2,3],[0,2,1,3]]),2,4)
        np.testing.assert_allclose(estimate,y.mean())
        np.testing.assert_allclose(variance,0)


if __name__=='__main__':
    unittest.main()
