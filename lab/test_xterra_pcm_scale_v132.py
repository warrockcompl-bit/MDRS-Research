"""PCM count accumulation: exact centering, full-range inputs and ratio parity."""
import ctypes as ct
import math
import os
import unittest
from native_workspace import native_workspace
from test_xterra_ref_stream import build, init, feed, Result
from xterra_adc_reference import ReferenceDemodulator


class PCMScaleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build_dir, load = cls.enterClassContext(native_workspace())
        cls.lib = build(cls.build_dir/'scale.so', os.environ.get('XR_CC','gcc'), load=load)


    def test_count_domain_moments_and_reset(self):
        s = init(self.lib); out = Result()
        a,b = -8388607,8388606
        self.assertEqual(self.lib.xr_push(ct.byref(s),0,1,a,b,ct.byref(out)),0)
        self.assertEqual((s.target.origin,s.ref.origin),(a,b))
        self.assertEqual(self.lib.xr_push(ct.byref(s),1,1,b,a,ct.byref(out)),0)
        d=b-a
        self.assertEqual((s.target.x,s.target.xx,s.ref.x,s.ref.xx),(d,d*d,-d,d*d))
        self.lib.xr_reset(ct.byref(s))
        self.assertEqual((s.target.x,s.target.xx,s.target.origin,s.ref.origin),(0,0,0,0))

    def test_extreme_dynamic_range_and_short_long_blocks(self):
        for fs,f,n in ((48000,12000,8),(192000,95900,400),(192000,6,65536),(192000,15000,65536)):
            for dc,amp in ((0,.9999997),(.999,.0009),(-.999,.0009)):
                with self.subTest(fs=fs,f=f,n=n,dc=dc,amp=amp):
                    a=[round(8388608*(dc+amp*math.cos(math.tau*((j*f)%fs)/fs))) for j in range(n)]
                    b=[round(8388608*(.5*math.cos(math.tau*((j*f)%fs)/fs+.3))) for j in range(n)]
                    oracle=ReferenceDemodulator(fs,f,n,.05,.1,.1).fit(a,b,0)
                    rc,r=feed(self.lib,init(self.lib,fs,f,n,sl=.1),a,b)
                    self.assertEqual((rc,oracle['quality_ok']),(1,1))
                    self.assertLess(abs(complex(r.i,r.q)-complex(oracle['i'],oracle['q'])),1e-7)
                    self.assertGreaterEqual(r.signal_residual_power,0)
                    self.assertLess(r.signal_residual_power,1e-9)

    def test_rail_taint_and_exact_constant(self):
        s=init(self.lib,sl=1e-12);r=Result();n=s.block
        ref=[round(8388608*.5*math.cos(math.tau*5000*j/48000)) for j in range(n)]
        for value in (-8388607,8388606):
            rc,r=feed(self.lib,s,[value]*n,ref,0 if value<0 else n)
            self.assertEqual((rc,r.reason,r.i,r.q,r.signal_residual_power),(1,0,0,0,0))
        self.assertEqual(feed(self.lib,s,[-8388608]*n,ref,2*n)[0],2)
        self.assertEqual(feed(self.lib,s,[8388607]*n,ref,3*n)[0],2)
        self.assertEqual(feed(self.lib,s,[8388606]*n,ref,4*n)[0],1)
