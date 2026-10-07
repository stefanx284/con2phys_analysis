"""Known outcomes for epoch counting, directional prediction, and other estimators."""
import unittest
import numpy as np
import pandas as pd
from con2phys_remaining import (interval_counts, validate_trials, ppc, fit_timescale,
    finite_history_gc, greedy_modularity, participation_ratio, permutation_entropy, decode_cv, Settings)


class RemainingTests(unittest.TestCase):
    def test_half_open_intervals(self):
        counts=interval_counts([np.array([-1.,0.,.1,.2,1.])],[0,.1],[.1,.2])
        np.testing.assert_array_equal(counts[:,0],[1,1])

    def test_overlap_and_invalid_order_are_audited(self):
        t=pd.DataFrame(dict(trial_start=[0,1,4],stim_start=[.2,1.2,4.5],
                            outcome=[.5,1.5,6],trial_end=[2,3,5]))
        audit,valid=validate_trials(t,10)
        self.assertTrue(audit.overlapping_trial.iloc[:2].all())
        self.assertFalse(audit.ordered_times.iloc[2])
        self.assertEqual(len(valid),0)

    def test_phase_known_limits(self):
        self.assertAlmostEqual(ppc(np.zeros(100)),1)
        self.assertLess(abs(ppc(np.arange(1000)*2*np.pi/1000)),.002)

    def test_exponential_recovery_and_extrapolation(self):
        t=np.arange(1,10)*.05
        result=fit_timescale(.3*np.exp(-t/.12)+.02)
        self.assertAlmostEqual(result['tau_ms'],120,places=2)
        self.assertTrue(np.isnan(fit_timescale(.3*np.exp(-t/1.)+.02)['tau_ms']))

    def test_directional_prediction(self):
        rng=np.random.default_rng(284)
        x=rng.normal(size=(12000,3))
        for t in range(1,len(x)):
            x[t,1]+=.8*x[t-1,0]
        values,_=finite_history_gc(x,1)
        self.assertGreater(values[(1,2)],.3)
        self.assertLess(values[(2,1)],.01)

    def test_dimension_and_modularity(self):
        self.assertAlmostEqual(participation_ratio(np.eye(5)),5)
        self.assertAlmostEqual(participation_ratio(np.ones((5,5))),1)
        a=np.zeros((6,6));a[:3,:3]=1;a[3:,3:]=1
        self.assertAlmostEqual(greedy_modularity(a),.5)
        self.assertAlmostEqual(greedy_modularity(np.ones((6,6))),0)

    def test_entropy_monotonic_and_random(self):
        self.assertAlmostEqual(permutation_entropy(np.arange(500)),0)
        rng=np.random.default_rng(284)
        self.assertGreater(permutation_entropy(rng.normal(size=5000)),.98)

    def test_decoding_predictive_and_constant_features(self):
        rng=np.random.default_rng(284)
        y=np.tile([0,1],150)
        x=(3*y+rng.normal(size=len(y)))[:,None]
        good=decode_cv(x,y,Settings())
        control=decode_cv(np.zeros_like(x),y,Settings())
        self.assertGreater(good['balanced_accuracy'],.85)
        self.assertGreater(good['bits'],.2)
        self.assertAlmostEqual(control['balanced_accuracy'],.5)


if __name__=='__main__':
    unittest.main()
