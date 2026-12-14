"""Run frozen stream contract against the freestanding variant and differential cases."""
import ctypes as ct
import unittest
import numpy as np
import test_mis_stream as baseline_tests
from native_workspace import native_workspace
from mis_stream_replay import build, state, replay

class EmbeddedStreamTests(baseline_tests.StreamTests):
    @classmethod
    def setUpClass(cls):
        cls.build_dir, load = cls.enterClassContext(native_workspace())
        cls.lib=build(cls.build_dir/'embedded.so',('-DMIS_EMBEDDED','-ffp-contract=off','-ffreestanding','-fno-builtin'), load=load)
        cls.base=build(cls.build_dir/'baseline.so',('-ffp-contract=off',), load=load)
    def test_all_ring_positions_bitwise(self):
        rng=np.random.default_rng(103)
        z=rng.normal(size=193*32)+1j*rng.normal(size=193*32)
        for axis in ([1,0],[0,1],[.6,.8],[-.8,.6]):
            a,b=replay(self.base,state(self.base,axis,.75),z)
            c,d=replay(self.lib,state(self.lib,axis,.75),z)
            np.testing.assert_array_equal(a.view('u4'),c.view('u4'))
            np.testing.assert_array_equal(b,d)
    def test_rejected_input_does_not_touch_output(self):
        s=state(self.lib,[1,0],.1);before=bytes(s);score=ct.c_float(123);alarm=ct.c_int(7)
        self.assertEqual(self.lib.mis_push(ct.byref(s),float('nan'),0,ct.byref(score),ct.byref(alarm)),-1)
        self.assertEqual((bytes(s),score.value,alarm.value),(before,123,7))
    def test_signed_zero_and_subnormals(self):
        z=np.resize(np.array([0.,-0.,1e-43,-1e-43,1e-38,-1e-38]),2000).astype('c16')
        a,b=replay(self.base,state(self.base,[1,0],0),z)
        c,d=replay(self.lib,state(self.lib,[1,0],0),z)
        np.testing.assert_array_equal(a.view('u4'),c.view('u4'));np.testing.assert_array_equal(b,d)
if __name__=='__main__':unittest.main()
