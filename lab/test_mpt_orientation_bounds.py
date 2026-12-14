import unittest
import numpy as np
from mpt_orientation_bounds import interval, interpolate, evaluate
from specimen_generalization import circular_delta

class TestOrientation(unittest.TestCase):
    def test_isotropic(self):
        c,h=interval(np.ones(3)*(1+1j)); self.assertAlmostEqual(c,45);self.assertAlmostEqual(h,0)
    def test_origin(self):
        self.assertEqual(interval(np.array([-1-1j,1+1j,0])),(0.,180.))
    def test_wrap(self):
        c,h=interval(np.array([1-1j,2+1j,1]));self.assertAlmostEqual(c,0);self.assertAlmostEqual(h,45)
    def test_reject(self):
        for e in ([1,2],[1,2,np.nan]):
            with self.assertRaises(ValueError):interval(e)
    def test_independent_bases(self):
        rng=np.random.default_rng(100)
        for _ in range(100):
            e=rng.normal(size=3)+1j*rng.uniform(.01,2,3)
            a,b=[np.linalg.qr(rng.normal(size=(3,3)))[0] for _ in range(2)]
            m=(a*e.real)@a.T+1j*(b*e.imag)@b.T
            u=rng.normal(size=(100,3));u/=np.linalg.norm(u,axis=1)[:,None]
            c,h=interval(e); p=np.degrees(np.angle(np.einsum('bi,ij,bj->b',u,m,u)))
            self.assertTrue(np.all(circular_delta(p,c)<=h+1e-10))
    def test_permutation_and_trace(self):
        f=np.array([4000.,16000.]);e=np.array([[1+3j,2+2j,3+1j],[4+1j,3+2j,2+3j]])
        r=interpolate(f,e); np.testing.assert_allclose(r,interpolate(f,e[:,::-1]));np.testing.assert_allclose(r.sum(1),np.interp(np.log([5000,8000,10000,15000]),np.log(f),e.real.sum(1))+6j)
    def test_common_shift(self):
        p=np.array([20.,40.,50.,70.]); q=p+127
        self.assertAlmostEqual(float(circular_delta(p[3]-p[0],q[3]-q[0])),0)
    def test_pair_bounds(self):
        a=np.tile([1+0j,1+2j,1+1j],(4,1));b=a*np.exp(.1j)
        r=evaluate({'coinA':a,'keyA':b});self.assertEqual(r['pairs'],1);self.assertEqual(r['modes']['5_15']['trace_overlap']['0'],0);self.assertEqual(r['modes']['5_15']['orientation_outer_overlap']['0'],1);self.assertEqual(r['relative_5_15']['overlap']['1'],1)
if __name__=='__main__':unittest.main()
