import unittest
import numpy as np
from sweep_detection_experiment import *

class SweepTest(unittest.TestCase):
    def test_kernel_norm(self):
        for d in (False,True):
            for k in BANK[d]: self.assertAlmostEqual(np.linalg.norm(k),1.)
    def test_detrend_moments(self):
        for k in BANK[True]:
            self.assertAlmostEqual(k.sum(),0.)
            self.assertAlmostEqual(np.dot(np.arange(len(k)),k),0.)
    def test_linear_rejection(self):
        s=scores((1+2j)*T+5j)['matched_detrended']
        self.assertLess(s[SEARCH].max(),1e-12)
    def test_phase_invariance(self):
        x=blank(np.random.default_rng(1),'ground_step')
        for m,v in scores(x).items(): np.testing.assert_allclose(v,scores(x*1j)[m],atol=1e-12)
    def test_target_peak(self):
        x=np.exp(-.5*((T-1.5)/.09)**2)*1j
        for v in scores(x).values(): self.assertLess(abs(T[v.argmax()]-1.5),.2)
    def test_input(self):
        for bad in ([0],np.full(N,np.nan)):
            with self.assertRaises(ValueError): scores(bad)
    def test_threshold(self):
        x=np.arange(100); self.assertEqual(threshold(x),94); self.assertEqual(sum(x>threshold(x)),5)
    def test_reproducible(self):
        a=experiment(3,4); self.assertEqual(a,experiment(3,4))
        for m,c in a['pooled'].items():
            self.assertLessEqual(c['false'],16)
            self.assertLessEqual(c['near_blank'],c['false'])
            self.assertTrue(all(h<=v<=16 for h,v in zip(c['hits'],c['any_alarm'])))
    def test_oracle(self):
        x=experiment(3,4,regime_oracle=True,test_seed=86003)
        self.assertTrue(x['regime_oracle'])
        self.assertEqual(x,experiment(3,4,regime_oracle=True,test_seed=86003))
if __name__=='__main__': unittest.main()
