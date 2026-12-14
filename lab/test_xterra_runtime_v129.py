"""Regression: reject unusable oscillator configs; fresh result on every path."""
import ctypes as ct
import math
import os
import unittest

from native_workspace import native_workspace
from test_xterra_ref_stream import build, init, feed, wave, State
import test_xterra_pcm_ingress as ingress
from test_xterra_pcm_ingress import Result, fields, prev
from xterra_adc_bridge import Demodulator


class BasisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build_dir, load = cls.enterClassContext(native_workspace())
        cls.lib = build(cls.build_dir/'stream.so', os.environ.get('XR_CC','gcc'), load=load)


    def test_near_nyquist_reject_without_mutation(self):
        s = init(self.lib)
        feed(self.lib,s,[0]*25,[0]*25)
        before = bytes(s)
        for fs, f, n in ((192000,95999,8),(48000,23999,8),(192000,95999,64)):
            w=math.tau*f/fs
            with self.assertRaisesRegex(ValueError,'ill-conditioned'):
                Demodulator(fs,f,n)
            self.assertEqual(self.lib.xr_init(ct.byref(s),n,math.cos(w),math.sin(w),.05,.1,0),-1)
            self.assertEqual(bytes(s),before)

    def test_basis_grid_matches_python(self):
        for fs in (48000,96000,192000):
            for n in (8,16,64,400,1600):
                for f in (math.ceil(2*fs/n),5000,15000,fs//2-1,fs//2-10,fs//2-100,fs//2-1000):
                    if n*f<2*fs or 2*f>=fs: continue
                    try: Demodulator(fs,f,n)
                    except ValueError: expected=-1
                    else: expected=0
                    w=math.tau*f/fs;s=State()
                    self.assertEqual(self.lib.xr_init(ct.byref(s),n,math.cos(w),math.sin(w),.05,.1,0),expected,(fs,f,n))


class ResultOwnershipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Reuse existing compiled binding, not its inherited test cases.
        ingress.IngressTests.setUpClass.__func__(cls)
        cls.helper=ingress.IngressTests()
        cls.helper.lib = cls.lib

    def test_bad_basis_at_pipeline_and_ingress_init(self):
        h=self.helper;s=h.init();p=prev.Pipeline()
        self.assertEqual(self.lib.xr_pipeline_init(ct.byref(p),*h.args()),0)
        w=math.tau*95999/192000
        args=(192000,95999,8,math.cos(w),math.sin(w),.05,.1,0,24000000,1,0,.02)
        for obj,fn,extra in ((p,self.lib.xr_pipeline_init,()),(s,self.lib.xi_init,(1,0))):
            before=bytes(obj)
            self.assertEqual(fn(ct.byref(obj),*extra,*args),-1)
            self.assertEqual(bytes(obj),before)

    def test_poisoned_output_on_every_status(self):
        h=self.helper;s=h.init();o=Result();x=wave(48000,5000,400)
        def push(seq,a,b,ok=1):
            ct.memset(ct.byref(o),0xa5,ct.sizeof(o))
            rc=h.push(s,seq,a,b,o,ok)
            if rc not in (1,2): self.assertEqual(fields(o.block),(0,)*11)
            return rc
        self.assertEqual(push(0,x[0],x[0]),0)
        self.assertEqual(push(0,0,0),3)
        self.assertEqual(push(2,x[0],x[0]),4)
        for j,v in enumerate(x[1:],3): rc=push(j,v,v)
        self.assertEqual(rc,1);self.assertEqual(o.block.dsp_status,2)
        self.assertAlmostEqual(o.block.ratio.i,1)
        for j in range(402,802): rc=push(j,0,0,0)
        self.assertEqual(rc,2);self.assertEqual(o.block.ratio.reason,1)
        self.assertEqual((o.block.detection.score,o.block.detection.alarm),(0,0))
        ct.memset(ct.byref(o),0xa5,ct.sizeof(o))
        self.assertEqual(self.lib.xi_push(None,0,1,0,0,ct.byref(o)),-1)
        self.assertEqual(fields(o.block),(0,)*11);self.assertEqual(o.flags,0)
        # Direct pipeline error, bypassing ingress.
        r=prev.Output();ct.memset(ct.byref(r),0xa5,ct.sizeof(r))
        self.assertEqual(self.lib.xr_pipeline_push(None,0,1,0,0,ct.byref(r)),-1)
        self.assertEqual(fields(r),(0,)*11)
