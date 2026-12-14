import unittest
import numpy as np
from scipy.signal import lfilter
from mis_latency_audit import minphase,pole,smooth_second_difference,recursive,diagnostics
from mis_sample_benchmark import KERNELS
from mis_prefix_audit import envelope

class LatencyAuditTests(unittest.TestCase):
    def setUp(self):
        self.hs=tuple(minphase(k) for k in KERNELS)
        self.ps=tuple(pole(k) for k in KERNELS)

    def test_design_and_affine_nulls(self):
        for k,h,a in zip(KERNELS,self.hs,self.ps):
            with self.subTest(width=len(k)):
                self.assertEqual(len(k),len(h)); self.assertAlmostEqual(np.linalg.norm(h),1.,places=12)
                self.assertAlmostEqual(h.sum(),0.,places=12)
                self.assertAlmostEqual(np.arange(len(h))@h,0.,places=11)
                self.assertLess(diagnostics(k,h,a)['relative_max_magnitude_error'],.002)
                self.assertTrue(0<a<1)

    def test_affine_rejection(self):
        x=10.+np.arange(1000)*.125
        self.assertTrue(np.allclose(envelope(x,self.hs),0.,atol=1e-11))
        for a in self.ps:np.testing.assert_array_equal(smooth_second_difference(x,a),0.)

    def test_recursive_independent_cascade(self):
        x=np.random.default_rng(123).normal(size=2000).cumsum()
        d=np.r_[0.,0.,np.diff(x,n=2)]
        for a in self.ps:
            with self.subTest(pole=a):
                expected=d.copy()
                for _ in range(4):expected=lfilter([1-a],[1,-a],expected)
                np.testing.assert_allclose(smooth_second_difference(x,a),expected,rtol=1e-8,atol=1e-13)

    def test_no_future_samples(self):
        rng=np.random.default_rng(5);x=rng.normal(size=800);y=x.copy();y[400:]+=rng.normal(size=400)*100
        for fn in (lambda z:envelope(z,self.hs),lambda z:recursive(z,self.ps,.5),lambda z:recursive(z,self.ps,1.)):
            np.testing.assert_array_equal(fn(x)[:400],fn(y)[:400])
            np.testing.assert_array_equal(fn(x)[:400],fn(x[:400]))

    def test_warmup(self):
        x=np.random.default_rng(42).normal(size=300)
        for fraction in (.5,1.):
            r=recursive(x,self.ps,fraction); n=int(np.ceil(49*fraction))-1
            np.testing.assert_array_equal(r[:n],0.); self.assertGreater(r[n],0.)

    def test_bounded_impulse_and_no_state_leak(self):
        x=np.zeros(10000);x[10]=1.
        for a in self.ps:
            r=smooth_second_difference(x,a);self.assertTrue(np.isfinite(r).all());self.assertLess(abs(r[-1]),1e-15)
            np.testing.assert_array_equal(smooth_second_difference(np.zeros(500),a),0.)

if __name__=='__main__':unittest.main()
