import unittest
import numpy as np
import adaptive_sweep_experiment as a
from sweep_detection_experiment import scores as old_scores

class AdaptiveSweepTests(unittest.TestCase):
    def test_delay_and_reference(self):
        self.assertEqual(a.DELAY,45)
        self.assertGreaterEqual(a.IDX[0]-max(a.OFFSETS),a.DELAY)
        self.assertTrue(np.all(a.OFFSETS>0))
    def test_causality(self):
        rng=np.random.default_rng(1)
        x=rng.normal(size=a.N)+1j*rng.normal(size=a.N)
        j=100; cutoff=a.IDX[j]+a.DELAY
        y=x.copy(); y[cutoff+1:]+=100
        for m in ('short_fixed','short_adaptive'):
            np.testing.assert_allclose(a.scores(x)[m][:j+1],a.scores(y)[m][:j+1])
    def test_long_reference(self):
        x=a.blank(np.random.default_rng(2),'ground_step')
        np.testing.assert_allclose(a.scores(x)['long_fixed'],old_scores(x)['matched_detrended'][a.IDX])
    def test_scale_invariance(self):
        x=a.blank(np.random.default_rng(3),'colored')*100
        np.testing.assert_allclose(a.scores(x)['short_adaptive'],a.scores(x*2)['short_adaptive'])
    def test_zero(self):
        for v in a.scores(np.zeros(a.N)).values():
            self.assertTrue(np.all(v==0))
    def test_invalid(self):
        for x in (np.zeros(2),np.full(a.N,np.nan)):
            with self.assertRaises(ValueError): a.scores(x)
    def test_pairing_and_reproducibility(self):
        r=a.run(5,6); self.assertEqual(r,a.run(5,6))
        for m,p in r['pooled'].items():
            self.assertLessEqual(p['false'],24)
            for h,g,l in zip(p['hits'],p['paired_gain'],p['paired_loss']):
                self.assertEqual(h,p['near_blank']+g-l)

if __name__=='__main__': unittest.main()
