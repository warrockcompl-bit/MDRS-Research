import unittest
import numpy as np
from mis_periodic_noise import notch,comb,disturbance,trace,amplitude,MODES

class PeriodicTests(unittest.TestCase):
    def test_constant(self):
        for periods in MODES.values():
            for f in (notch,comb):
                np.testing.assert_allclose(f(np.full(1000,3.),periods),3.,atol=1e-10)
    def test_comb_cancel(self):
        for p in (64,128):
            x=np.sin(2*np.pi*np.arange(1024)/p+.3)
            np.testing.assert_allclose(comb(x,(p,))[p//2:],0.,atol=1e-13)
    def test_notch_cancel_after_settling(self):
        for p in (64,128):
            x=np.sin(2*np.pi*np.arange(8192)/p+.3)
            self.assertLess(np.max(np.abs(notch(x,(p,))[-256:])),1e-10)
    def test_prefix(self):
        x=np.random.default_rng(2).normal(size=1024)
        for f in (notch,comb):
            np.testing.assert_array_equal(f(x,(64,128))[:300],f(x[:300],(64,128)))
    def test_comb_short(self):
        np.testing.assert_array_equal(comb([2,4],(64,)),[2,3])
    def test_tone_scale(self):
        for p in (64,128):
            x=amplitude(p,.1)*np.sin(2*np.pi*np.arange(2048)/p)
            self.assertAlmostEqual(trace(x).max(),.15,delta=.001)
    def test_weak(self):
        np.testing.assert_allclose(disturbance(500,'weak64',.1,.2),disturbance(500,'tone64',.1,.2)/3)
    def test_nominal(self):
        np.testing.assert_array_equal(disturbance(50,'nominal',.1,0),np.zeros(50))
    def test_drift_finite(self):
        self.assertTrue(np.isfinite(disturbance(500,'drift64to128',.1,.4)).all())
    def test_unknown(self):
        with self.assertRaises(ValueError):disturbance(50,'nope',.1,0)
if __name__=='__main__':unittest.main()
