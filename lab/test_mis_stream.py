import ctypes as ct
import unittest
import numpy as np
from native_workspace import native_workspace
from mis_stream_replay import build, state, replay, reference

class StreamTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build_dir, load = cls.enterClassContext(native_workspace());cls.lib=build(cls.build_dir/'test.so', load=load)

    def test_invalid_init_preserves_state(self):
        s=state(self.lib,[1,0],.1);before=bytes(s)
        for axis,limit in [([0,0],1),([1,0],-1),([float('nan'),0],1),([1,0],float('inf'))]:
            self.assertEqual(self.lib.mis_init(ct.byref(s),*axis,limit),-1);self.assertEqual(bytes(s),before)
    def test_startup(self):
        s=state(self.lib,[1,0],.1);v=ct.c_float();a=ct.c_int()
        for j in range(50):
            self.assertEqual(self.lib.mis_push(ct.byref(s),1,0,ct.byref(v),ct.byref(a)),int(j>=48));self.assertEqual(a.value,0)
    def test_reference_and_wrap(self):
        rng=np.random.default_rng(42);z=rng.normal(size=5000)+1j*rng.normal(size=5000);axis=[.6,.8];lim=1.3
        v,a=replay(self.lib,state(self.lib,axis,lim),z);r=reference(z,axis)
        np.testing.assert_allclose(v,r,atol=3e-6,rtol=3e-6);np.testing.assert_array_equal(a,r>lim)
    def test_chunk_boundaries(self):
        z=np.random.default_rng(1).normal(size=1800)+0j;s=state(self.lib,[1,0],.6)
        whole=replay(self.lib,s,z);self.lib.mis_reset(ct.byref(s));chunks=[replay(self.lib,s,c) for c in np.split(z,[1,48,49,97,192,193,194,800])]
        for k in range(2):np.testing.assert_array_equal(np.concatenate([c[k] for c in chunks]),whole[k])
    def test_reset(self):
        s=state(self.lib,[1,0],.1);replay(self.lib,s,np.arange(500)+0j);self.lib.mis_reset(ct.byref(s));z=np.ones(200)+0j
        np.testing.assert_array_equal(replay(self.lib,s,z)[0],replay(self.lib,state(self.lib,[1,0],.1),z)[0])
    def test_invalid_sample_preserves_state(self):
        s=state(self.lib,[1,0],.1);replay(self.lib,s,np.ones(200)+0j);before=bytes(s);v=ct.c_float();a=ct.c_int()
        for i,q in [(float('nan'),0),(1,float('inf')),(1e35,0)]:
            self.assertEqual(self.lib.mis_push(ct.byref(s),i,q,ct.byref(v),ct.byref(a)),-1);self.assertEqual(bytes(s),before)
    def test_causality(self):
        z=np.random.default_rng(2).normal(size=500)+0j;zz=z.copy();zz[250:]*=100
        a=replay(self.lib,state(self.lib,[1,0],.1),z);b=replay(self.lib,state(self.lib,[1,0],.1),zz)
        for x,y in zip(a,b):np.testing.assert_array_equal(x[:250],y[:250])
    def test_constant_and_linear(self):
        z=np.arange(1000)*.01+10+0j;v,a=replay(self.lib,state(self.lib,[1,0],.01),z)
        self.assertLess(v.max(),1e-4);self.assertFalse(a.any())
    def test_strict_threshold(self):
        z=np.random.default_rng(5).normal(size=300)+0j;v,_=replay(self.lib,state(self.lib,[1,0],0),z)
        _,a=replay(self.lib,state(self.lib,[1,0],float(v.max())),z);self.assertFalse(a.any())
if __name__=='__main__':unittest.main()
