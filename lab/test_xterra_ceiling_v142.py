"""Relative residual ceiling uncertainty regression (synthetic PCM24 only)."""
import os
import unittest

import numpy as np
from native_workspace import native_workspace
from test_xterra_ref_stream import build, init, feed
from test_xterra_residual_v130 import tone


def relative_residual(fs, f, n, signal, reference):
    angle = 2*np.pi*((np.arange(n, dtype=np.int64)*f) % fs)/fs
    design = np.column_stack((np.ones(n), np.cos(angle), np.sin(angle)))
    y = np.column_stack((signal, reference))/2**23
    coefficients = np.linalg.lstsq(design, y, rcond=None)[0]
    rms = np.sqrt(np.mean((y-design@coefficients)**2, axis=0))
    return rms / np.linalg.norm(coefficients[1:, 1])


class RelativeCeilingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build_dir, load = cls.enterClassContext(native_workspace())
        cls.lib = build(cls.build_dir/'stream.so', os.environ.get('XR_CC','gcc'), load=load)


    def test_signal_boundary(self):
        fs,f,n=192000,95999,400
        a=tone(fs,5000,n,.05); b=tone(fs,f,n,.3,.6,.7)
        limit=relative_residual(fs,f,n,a,b)[0]
        # v141 accepted this threshold even though it lies inside its own
        # reference-power engineering uncertainty band. Not a false accept
        # relative to the nominal SVD: the ceiling is slightly above it.
        rc,r=feed(self.lib,init(self.lib,fs,f,n,rl=.9,sl=limit*(1+1e-8)),a,b)
        self.assertEqual((rc,r.reason,r.i,r.q),(2,6,0,0))

    def test_both_gates(self):
        for fs,f,n in ((192000,95999,400),(192000,95990,400),(48000,5000,400),(192000,15000,1600)):
            a=tone(fs,7000,n,.05)
            b=[x+y for x,y in zip(tone(fs,f,n,.3,.5,.7),tone(fs,7000,n,.02))]
            sl,rl=relative_residual(fs,f,n,a,b)
            for gate in ('ref','signal'):
                for factor,expected in ((1-1e-4,4 if gate=='ref' else 5),(1-1e-12,6),(1+1e-12,6),(1+1e-4,0)):
                    with self.subTest(f=f,n=n,gate=gate,factor=factor):
                        s=init(self.lib,fs,f,n,rl=rl*factor if gate=='ref' else .9,sl=sl*factor if gate=='signal' else 0)
                        rc,r=feed(self.lib,s,a,b)
                        self.assertEqual((rc,r.reason),(2 if expected else 1,expected))
                        if expected:self.assertEqual((r.i,r.q),(0,0))

    def test_constant_signal_and_recovery(self):
        fs,f,n=192000,95999,400
        a=tone(fs,5000,n,.05); b=tone(fs,f,n,.3,.6,.7)
        sl=relative_residual(fs,f,n,a,b)[0]*(1+1e-8)
        s=init(self.lib,fs,f,n,rl=.9,sl=sl)
        self.assertEqual(feed(self.lib,s,a,b)[0],2)
        rc,r=feed(self.lib,s,[123456]*n,b,n)
        self.assertEqual((rc,r.reason,r.i,r.q),(1,0,0,0))
