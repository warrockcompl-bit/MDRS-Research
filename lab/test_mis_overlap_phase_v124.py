import unittest
import numpy as np
from mis_overlap_audit import aligned, event_peaks, local_peaks, match, DELAYS, MAX_DELAY, LOOK
from mis_phase_margin import extrema

class Overlap(unittest.TestCase):
    def test_alignment(self):
        s=np.zeros((3,300))
        for i,d in enumerate(DELAYS): s[i,100+d]=i+1
        v=aligned(s); self.assertEqual(np.flatnonzero(v).tolist(),[100+MAX_DELAY]);self.assertEqual(v[100+MAX_DELAY],3)
    def test_alignment_prefix(self):
        s=np.random.default_rng(124).random((3,200))
        for n in (1,16,48,96,199): np.testing.assert_array_equal(aligned(s[:,:n]),aligned(s)[:n])
    def test_peaks_and_plateau(self):
        v=np.zeros(150);v[40:43]=3;v[80]=4
        self.assertEqual(local_peaks(v,1),[40,80]);self.assertEqual(event_peaks(v,1),[40,80])
    def test_causal_confirmation(self):
        v=np.random.default_rng(124).random(300);p=local_peaks(v,.5)
        for n in range(2*LOOK+1,len(v)+1): self.assertEqual(local_peaks(v[:n],.5),[i for i in p if i+LOOK<n])
    def test_distinct(self):
        self.assertEqual(match([40],40,45),(True,False));self.assertEqual(match([40,60],40,60),(True,True));self.assertEqual(match([80],40,80),(False,False))
    def test_invalid(self):
        with self.assertRaises(ValueError): aligned(np.ones((2,100)))
        with self.assertRaises(ValueError): local_peaks([0,np.nan],1)
        with self.assertRaises(ValueError): local_peaks([0,1],-1)
    def test_no_future_padding(self):
        v=np.zeros(100);v[-1]=10; self.assertEqual(local_peaks(v,1),[])

class Phase(unittest.TestCase):
    def test_analytic(self):
        lo,hi=extrema([1,0,3],[0,1,4],90);np.testing.assert_allclose(lo,[0,0,0],atol=1e-14);np.testing.assert_allclose(hi,[1,1,5])
    def test_zero(self):
        a=np.array([-2.,0.,1.]);lo,hi=extrema(a,[4,5,6],0);np.testing.assert_array_equal(lo,abs(a));np.testing.assert_array_equal(hi,abs(a))
    def test_grid_independent(self):
        a,b=np.random.default_rng(124).normal(size=(2,256))
        for deg in (.1,.25,.5,1,2,5,30,90):
            t=np.deg2rad(np.linspace(-deg,deg,4097));v=abs(a[:,None]*np.cos(t)+b[:,None]*np.sin(t));lo,hi=extrema(a,b,deg)
            self.assertTrue(np.all(lo<=v.min(1)+1e-12));self.assertTrue(np.all(hi>=v.max(1)-1e-12))
            self.assertLess(np.max(v.min(1)-lo),.002);self.assertLess(np.max(hi-v.max(1)),1e-5)
    def test_monotonic(self):
        a,b=np.random.default_rng(42).normal(size=(2,100));lo,hi=extrema(a,b,0)
        for d in (.1,1,5,45,90):
            l,h=extrema(a,b,d);self.assertTrue(np.all(l<=lo+1e-12));self.assertTrue(np.all(h>=hi-1e-12));lo,hi=l,h
    def test_invalid(self):
        for d in (-1,91,np.nan):
            with self.assertRaises(ValueError): extrema(1,1,d)
        with self.assertRaises(ValueError): extrema(np.inf,1,5)
