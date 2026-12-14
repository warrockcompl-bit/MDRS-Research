import unittest
import numpy as np
from mis_selective_emi import cancel,gated_trace,noise,timing,comb_response,WARMUP,HALF,GUARD
from mis_periodic_noise import trace

class SelectiveTests(unittest.TestCase):
    def test_constant(self):
        x=np.full(1024,5.);y,g=cancel(x,.1)
        np.testing.assert_array_equal(x,y);self.assertFalse(g.any())
    def test_tone(self):
        for p in (64,128):
            x=2*np.cos(2*np.pi*np.arange(1024)/p+.4);y,g=cancel(x,1)
            self.assertTrue(g[2*HALF+GUARD:].all());np.testing.assert_allclose(y[2*HALF+GUARD:],0,atol=1e-13)
    def test_two_tones(self):
        t=np.arange(1024);x=2*np.sin(2*np.pi*t/64)+3*np.cos(2*np.pi*t/128)
        y,g=cancel(x,1);np.testing.assert_allclose(y[2*HALF+GUARD:],0,atol=1e-12)
    def test_weak_bypass(self):
        x=.1*np.sin(2*np.pi*np.arange(1024)/64);y,g=cancel(x,1)
        np.testing.assert_array_equal(x,y);self.assertFalse(g.any())
    def test_prefix(self):
        x=np.random.default_rng(1).normal(size=2048)+np.sin(2*np.pi*np.arange(2048)/64)*5
        y,g=gated_trace(x,1);a,b=gated_trace(x[:700],1)
        np.testing.assert_array_equal(y[:700],a);np.testing.assert_array_equal(g[:700],b)
    def test_short(self):
        x=np.arange(12.);y,g=cancel(x,1);np.testing.assert_array_equal(x,y);self.assertFalse(g.any())
    def test_startup(self):
        x=np.sin(2*np.pi*np.arange(1000)/64);y,g=gated_trace(x,.1)
        np.testing.assert_array_equal(y[:48+2*HALF+GUARD],trace(x)[:48+2*HALF+GUARD]);self.assertFalse(g[:48+2*HALF+GUARD].any());self.assertEqual(WARMUP,480)
    def test_bad_input(self):
        for x,lim in (([np.nan],1),([1],0),([1],np.nan),([[1]],1)):
            with self.assertRaises(ValueError):cancel(x,lim)
    def test_burst(self):
        x=noise(999,'burst64',1,.2);self.assertFalse(x[:333].any());self.assertFalse(x[666:].any());self.assertTrue(x[333:666].any())
    def test_comb_response(self):
        g={v['period_samples']:v['gain'] for v in comb_response()}
        self.assertAlmostEqual(g[64],0);self.assertAlmostEqual(g[128],0);self.assertAlmostEqual(g[96],.25);self.assertAlmostEqual(g[32],1)
    def test_timing(self):
        a=np.zeros(200,dtype=bool);b=a.copy();a[10]=True;b[100]=True
        self.assertEqual(timing(a,b),(-90,False));a[120]=True;self.assertEqual(timing(a,b),(-90,True));self.assertEqual(timing(a,np.zeros_like(b)),(None,False))
if __name__=='__main__':unittest.main()
