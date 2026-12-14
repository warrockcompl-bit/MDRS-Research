import ctypes as ct
import unittest
import numpy as np
from native_workspace import native_workspace
from mis_numeric_audit import quantize, add_metric
from mis_center_audit import FLAGS
from mis_stream_replay import build, state, replay, reference

class NumericTests(unittest.TestCase):
    def test_quantizer_range(self):
        z=np.array([-2+0j,-1+1j,0j,.5-.5j,1+2j]); q,n=quantize(z,1,8)
        self.assertEqual(n,2);self.assertLessEqual(np.max(np.abs(q.real)),1);self.assertLessEqual(np.max(np.abs(q.imag)),1)
        self.assertEqual(q[2],0j);self.assertEqual(q[1],-1+1j)
    def test_quantizer_resolution(self):
        z=np.linspace(-1,1,1001)*(1+1j)
        for bits in (8,12,16,24):
            q,n=quantize(z,1,bits);self.assertEqual(n,0)
            self.assertLessEqual(np.max(np.abs(q.real-z.real)),.5/((1<<(bits-1))-1)+1e-14)
    def test_invalid(self):
        for scale,bits in ((0,8),(float('nan'),8),(1,1),(1,25)):
            with self.assertRaises(ValueError):quantize(np.array([1j]),scale,bits)
        with self.assertRaises(ValueError):quantize(np.array([complex(float('nan'),0)]),1,8)
    def test_metrics(self):
        d={};add_metric(d,'x',True,False,2,5);add_metric(d,'x',False,True,0,6)
        self.assertEqual(d['x'],dict(sweeps=2,alarms=1,added=1,lost=1,clipped_sweeps=1,clipped_rows=2,rows=11))

class CenterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build_dir, load = cls.enterClassContext(native_workspace());p=cls.build_dir
        cls.base=build(p/'base.so',FLAGS, load=load);cls.center=build(p/'center.so',FLAGS+('-DMIS_CENTERED',), load=load);cls.host=build(p/'host.so',('-DMIS_CENTERED','-ffp-contract=off'), load=load)

    def test_constant(self):
        for v in (1.,1e6,1e20,-1e20):
            a,b=replay(self.center,state(self.center,[1,0],.01),np.full(1000,v)+0j)
            self.assertFalse(a.any());self.assertFalse(b.any())
    def test_reference(self):
        z=np.random.default_rng(104).normal(size=5000)+1j*np.random.default_rng(105).normal(size=5000)
        a,b=replay(self.center,state(self.center,[.6,.8],.7),z);r=reference(z,[.6,.8])
        np.testing.assert_allclose(a,r,rtol=4e-6,atol=4e-6);np.testing.assert_array_equal(b,r>.7)
    def test_dc_invariance(self):
        z=np.random.default_rng(106).integers(-50,50,2000).astype('c16');x=z+2**20
        a,_=replay(self.center,state(self.center,[1,0],.7),z);b,_=replay(self.center,state(self.center,[1,0],.7),x)
        np.testing.assert_array_equal(a,b)
    def test_wrap_and_host_parity(self):
        z=np.random.default_rng(107).normal(size=193*9)+1j;axis=[.6,.8]
        a,b=replay(self.center,state(self.center,axis,.5),z);c,d=replay(self.host,state(self.host,axis,.5),z)
        np.testing.assert_array_equal(a.view('u4'),c.view('u4'));np.testing.assert_array_equal(b,d)
    def test_gap_reset(self):
        s=state(self.center,[1,0],.1);replay(self.center,s,np.arange(600)+0j);self.center.mis_reset(ct.byref(s))
        z=np.ones(250)+0j; a,b=replay(self.center,s,z);c,d=replay(self.center,state(self.center,[1,0],.1),z)
        np.testing.assert_array_equal(a,c);np.testing.assert_array_equal(b,d)
    def test_causality(self):
        z=np.random.default_rng(108).normal(size=600)+0j;w=z.copy();w[300:]*=10
        a=replay(self.center,state(self.center,[1,0],.5),z);b=replay(self.center,state(self.center,[1,0],.5),w)
        for x,y in zip(a,b):np.testing.assert_array_equal(x[:300],y[:300])
if __name__=='__main__':unittest.main()
