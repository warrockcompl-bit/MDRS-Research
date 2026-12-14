"""Synthetic reference-floor boundary regression. No physical ADC samples."""
import ctypes as ct
import math
import os
import unittest

import numpy as np
from native_workspace import native_workspace
from test_xterra_ref_stream import build, init, feed
from test_xterra_residual_v130 import tone
from test_xterra_ref_pipeline import Pipeline, Output
import test_xterra_ref_pipeline as pipeline_tests


def oracle(fs, f, n, x):
    # Independent SVD solve using the nominal discrete oscillator.
    angle = math.tau * ((np.arange(n, dtype=np.int64) * f) % fs) / fs
    a = np.column_stack((np.ones(n), np.cos(angle), np.sin(angle)))
    y = (np.asarray(x, dtype=np.float64) - x[0]) / (1 << 23)
    _, i, q = np.linalg.lstsq(a, y, rcond=None)[0]
    return math.hypot(i, q)


class FloorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build_dir, load = cls.enterClassContext(native_workspace())
        cls.lib = build(cls.build_dir/'stream.so', os.environ.get('XR_CC','gcc'), load=load)


    def test_original_false_accept(self):
        fs, f, n = 192000, 15000, 65536
        x = tone(fs,f,n,.1,.8,.3)
        a = oracle(fs,f,n,x)
        floor = a * (1+1e-14)
        self.assertGreater(floor,a)
        rc,r=feed(self.lib,init(self.lib,fs,f,n,floor=floor),x,x)
        self.assertEqual((rc,r.reason,r.i,r.q),(2,6,0,0))

    def test_floor_grid(self):
        for fs,f,n in ((48000,5000,400),(192000,15000,65536),
                       (192000,95900,400),(192000,6,65536)):
            for amp,dc,phase in ((.3,.2,.7),(.1,.8,.3),(.0001,.8,.7)):
                x=tone(fs,f,n,amp,dc,phase); a=oracle(fs,f,n,x)
                for factor in (1-1e-4,1-1e-14,1+1e-14,1+1e-4):
                    with self.subTest(fs=fs,f=f,n=n,amp=amp,factor=factor):
                        rc,r=feed(self.lib,init(self.lib,fs,f,n,floor=a*factor),x,x)
                        if factor==1-1e-4:
                            self.assertEqual((rc,r.reason),(1,0))
                        elif factor==1+1e-4:
                            self.assertEqual((rc,r.reason),(2,3))
                        else:
                            self.assertEqual(rc,2)
                            self.assertIn(r.reason,(3,6))
                            self.assertEqual((r.i,r.q),(0,0))

    def test_recovery(self):
        fs,f,n=48000,5000,400
        x=tone(fs,f,n,.1,.2,.7); a=oracle(fs,f,n,x)
        s=init(self.lib,fs,f,n,floor=a*(1-1e-14)); rc,r=feed(self.lib,s,x,x)
        self.assertEqual(rc,2)
        y=tone(fs,f,n,.2,.2,.7)
        rc,r=feed(self.lib,s,y,y,n)
        self.assertEqual((rc,r.reason,r.i,r.q),(1,0,1,0))


class FloorPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pipeline_tests.PipelineTests.setUpClass.__func__(cls)


    def test_ambiguous_block_resets_detector(self):
        fs,f,n=48000,5000,400
        x=tone(fs,f,n,.1,.2,.7); y=tone(fs,f,n,.2,.2,.7)
        floor=oracle(fs,f,n,x)*(1-1e-14); w=math.tau*f/fs
        p=Pipeline(); o=Output()
        self.assertEqual(self.lib.xr_pipeline_init(ct.byref(p),fs,f,n,math.cos(w),math.sin(w),floor,.1,0,120000,1,0,.02),0)
        seq=0
        for block in [y]*49+[x]+[y]:
            for a in block:
                rc=self.lib.xr_pipeline_push(ct.byref(p),seq,1,a,a,ct.byref(o));seq+=1
            if seq==49*n:self.assertEqual(o.dsp_status,3)
            if seq==50*n:
                self.assertEqual((rc,o.ratio.reason,o.dsp_status,o.detection.alarm),(2,6,1,0))
                self.assertEqual(p.detector.dsp.count,0)
        self.assertEqual((rc,o.dsp_status,p.detector.dsp.count),(1,2,1))
