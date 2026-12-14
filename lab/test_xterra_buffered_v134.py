"""Synthetic complete-buffer evaluation; no detector samples or device access."""
import ctypes as ct
import math
import os
from pathlib import Path
import random
import subprocess
import unittest
from native_workspace import native_workspace
from test_xterra_ref_stream import State, Result, init, feed
from test_xterra_residual_v130 import tone
from xterra_adc_bridge import Demodulator


class BufferedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build_dir, load = cls.enterClassContext(native_workspace())
        root=Path(__file__).resolve().parent; dest=cls.build_dir/'buffered.so'
        subprocess.run([os.environ.get('XR_CC','gcc'),'-std=c99','-O2','-Wall','-Wextra','-Werror','-ffp-contract=off','-DXR_BUFFERED_REFINEMENT','-shared','-fPIC',str(root/'xterra_ref_stream.c'),'-o',str(dest)],check=True)
        cls.lib=load(dest); l=cls.lib
        l.xr_init.argtypes=[ct.POINTER(State),ct.c_uint32]+[ct.c_double]*5; l.xr_init.restype=ct.c_int
        l.xr_push.argtypes=[ct.POINTER(State),ct.c_uint32,ct.c_int,ct.c_int32,ct.c_int32,ct.POINTER(Result)];l.xr_push.restype=ct.c_int
        l.xr_buffered_evaluate.argtypes=[ct.POINTER(State),ct.POINTER(ct.c_int32),ct.POINTER(ct.c_int32),ct.c_uint32,ct.POINTER(Result)];l.xr_buffered_evaluate.restype=ct.c_int

    def evaluate(self,s,a,b):
        n=len(a);x=(ct.c_int32*n)(*a);y=(ct.c_int32*n)(*b);o=Result()
        ct.memset(ct.byref(o),0xa5,ct.sizeof(o));before=bytes(s)
        rc=self.lib.xr_buffered_evaluate(ct.byref(s),x,y,n,ct.byref(o))
        self.assertEqual(bytes(s),before); self.assertEqual(list(x),a);self.assertEqual(list(y),b)
        return rc,o
    def test_reference_grid_resolves_streaming_uncertainty(self):
        for fs,f,n in ((48000,5000,400),(96000,8000,800),(192000,15000,1600),(192000,15000,65536),(192000,95900,400),(192000,6,65536)):
            for amp,dc,phase in ((.1,.8,.3),(.3,-.2,.7),(.7,.1,0)):
                x=tone(fs,f,n,amp,dc,phase);d=Demodulator(fs,f,n).fit(x,0)
                rel=d['residual_rms']/math.hypot(d['i'],d['q'])
                for factor in (.5,2,10000):
                    with self.subTest(fs=fs,f=f,n=n,amp=amp,factor=factor):
                        s=init(self.lib,fs,f,n,floor=.01,rl=rel*factor)
                        rc,o=self.evaluate(s,x,x)
                        self.assertEqual((rc,o.reason),(2,4) if factor<1 else (1,0))
                        self.assertAlmostEqual(o.ref_residual_power/d['residual_rms']**2,1,places=3)
                        if rc==1:self.assertEqual((o.i,o.q),(1,0))
    def test_signal_gate_and_threshold_ambiguity(self):
        fs,f,n=48000,5000,400;ref=tone(fs,f,n,.3);sig=tone(fs,f,n,.2,.5,.7)
        d=Demodulator(fs,f,n);a=d.fit(sig,0);b=d.fit(ref,0)
        rel=a['residual_rms']/math.hypot(b['i'],b['q'])
        for factor,expected in ((.5,(2,5)),(1,(2,6)),(2,(1,0))):
            s=init(self.lib,fs,f,n,sl=rel*factor)
            rc,o=self.evaluate(s,sig,ref);self.assertEqual((rc,o.reason),expected)
        rc,o=self.evaluate(init(self.lib,sl=1e-100),[7654321]*n,ref)
        self.assertEqual((rc,o.reason,o.i,o.q,o.signal_residual_power),(1,0,0,0,0))
    def test_noise_grid_reference_and_ratio(self):
        rng=random.Random(134);fs,f,n=48000,5000,400;d=Demodulator(fs,f,n)
        for noise in (1,20,1000,100000):
            for _ in range(12):
                sig=[v+rng.randint(-noise,noise) for v in tone(fs,f,n,.1,.2,rng.random()*6)]
                ref=[v+rng.randint(-noise,noise) for v in tone(fs,f,n,.3,-.2,rng.random()*6)]
                a,b=d.fit(sig,0),d.fit(ref,0);z=complex(a['i'],a['q'])/complex(b['i'],b['q'])
                rel=b['residual_rms']/math.hypot(b['i'],b['q'])
                for factor in (.5,2):
                    with self.subTest(noise=noise,factor=factor):
                        rc,o=self.evaluate(init(self.lib,rl=rel*factor),sig,ref)
                        self.assertEqual((rc,o.reason),(2,4) if factor<1 else (1,0))
                        self.assertAlmostEqual(o.ref_residual_power/b['residual_rms']**2,1,places=4)
                        if rc==1:self.assertLess(abs(complex(o.i,o.q)-z),1e-10)
    def test_bad_samples_and_shape_do_not_mutate_stream(self):
        s=init(self.lib);self.lib.xr_push(ct.byref(s),12,1,100,100,ct.byref(Result()))
        x=tone(48000,5000,400,.3)
        for bad in (-2147483648,-8388608,8388607,2147483647):
            for channel in (0,1):
                y=x.copy();y[399]=bad
                rc,o=self.evaluate(s,y if channel==0 else x,y if channel==1 else x)
                self.assertEqual((rc,o.reason,o.i,o.q),(2,1,0,0))
        rc,o=self.evaluate(s,x[:-1],x[:-1]);self.assertEqual((rc,o.reason,o.i,o.q),(-1,0,0,0))
        before=bytes(s);o=Result();ct.memset(ct.byref(o),0xa5,ct.sizeof(o))
        self.assertEqual(self.lib.xr_buffered_evaluate(ct.byref(s),None,None,400,ct.byref(o)),-1)
        self.assertEqual((o.i,o.q,o.ref_power,o.ref_residual_power,o.signal_residual_power,o.reason),(0,0,0,0,0,0));self.assertEqual(bytes(s),before)
        rc,o=self.evaluate(s,x,[0]*400);self.assertEqual((rc,o.reason),(2,3))
