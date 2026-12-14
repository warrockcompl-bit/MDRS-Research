"""PCM24 synthetic regressions for cancellation and optional signal gate."""
import ctypes as ct
import math
import os
from pathlib import Path
import tempfile
import unittest

from native_workspace import native_workspace
from test_xterra_ref_stream import build, init, feed
from xterra_adc_bridge import Demodulator, SCALE
from xterra_adc_reference import ReferenceDemodulator, replay


def tone(fs, f, n, amp, dc=0, phase=0):
    return [round(SCALE*(dc+amp*math.cos(math.tau*((j*f)%fs)/fs+phase))) for j in range(n)]


class ResidualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build_dir, load = cls.enterClassContext(native_workspace())
        cls.lib = build(cls.build_dir/'stream.so', os.environ.get('XR_CC','gcc'), load=load)


    def test_false_acceptance_reproducer(self):
        fs,f,n=192000,15000,400
        x=tone(fs,f,n,.7)
        oracle=Demodulator(fs,f,n).fit(x,0)
        relative=oracle['residual_rms']/math.hypot(oracle['i'],oracle['q'])
        self.assertGreater(relative,4e-8)
        self.assertEqual(ReferenceDemodulator(fs,f,n,.01,relative/2).fit(x,x,0)['reason'],'reference_residual')
        rc,r=feed(self.lib,init(self.lib,fs,f,n,floor=.01,rl=relative/2),x,x)
        self.assertEqual((rc,r.reason),(2,6))
        self.assertEqual((r.i,r.q),(0,0))

    def test_subnormal_ceiling_cannot_disable_gate(self):
        s=init(self.lib);before=bytes(s);w=math.tau*5000/48000
        for rl,sl in ((1e-200,0),(.1,1e-200)):
            self.assertEqual(self.lib.xr_init(ct.byref(s),400,math.cos(w),math.sin(w),.05,rl,sl),-1)
            self.assertEqual(bytes(s),before)
            with self.assertRaises(ValueError):ReferenceDemodulator(48000,5000,400,.05,rl,sl)

    def test_oracle_constant_dc_and_signal_gate(self):
        fs,f,n=48000,5000,400
        d=Demodulator(fs,f,n).fit([7654321]*n,123456789)
        self.assertEqual((d['i'],d['q'],d['residual_rms']),(0,0,0))
        self.assertEqual(d['dc'],7654321/SCALE)
        ref=tone(fs,f,n,.3)
        sig=[a+b for a,b in zip(tone(fs,f,n,.2),tone(fs,7000,n,.08))]
        self.assertEqual(ReferenceDemodulator(fs,f,n,.05,.1).fit(sig,ref,0)['reason'],'ok')
        self.assertEqual(ReferenceDemodulator(fs,f,n,.05,.1,.1).fit(sig,ref,0)['reason'],'signal_residual')
        self.assertEqual(feed(self.lib,init(self.lib,sl=.1),sig,ref)[1].reason,5)
        # Exactly constant target is provably zero residual, even at tight ceiling.
        rc,r=feed(self.lib,init(self.lib,sl=1e-12),[7654321]*n,ref)
        self.assertEqual((rc,r.reason,r.i,r.q),(1,0,0,0))

    def test_tight_signal_ceiling_reports_resolution(self):
        fs,f,n=192000,15000,1600
        ref=tone(fs,f,n,.3)
        sig=tone(fs,f,n,.7)
        rc,r=feed(self.lib,init(self.lib,fs,f,n,sl=1e-9),sig,ref)
        self.assertEqual((rc,r.reason),(2,6))

    def test_oracle_grid_no_false_acceptance(self):
        # Thresholds straddle the independently evaluated time-domain residual.
        # This is a finite synthetic test, not proof of a rigorous FP interval.
        for fs,f,n in ((48000,5000,400),(96000,8000,800),(192000,15000,1600),
                       (192000,15000,65536),(192000,95900,400),(192000,6,65536)):
            for amp,dc,phase in ((.1,.8,.3),(.3,-.2,.7),(.7,.1,0)):
                x=tone(fs,f,n,amp,dc,phase)
                d=Demodulator(fs,f,n).fit(x,0)
                rel=d['residual_rms']/math.hypot(d['i'],d['q'])
                self.assertGreater(rel,0)
                for factor in (.5,2,10000):
                    limit=rel*factor
                    rc,r=feed(self.lib,init(self.lib,fs,f,n,floor=.01,rl=limit),x,x)
                    with self.subTest(fs=fs,f=f,n=n,amp=amp,factor=factor):
                        if factor<1:self.assertEqual(rc,2)
                        if rc==1:self.assertGreater(factor,1)
                        if factor==10000:self.assertEqual(rc,1)

    def test_cli_replay_signal_gate(self):
        fs,f,n=48000,5000,400
        with tempfile.TemporaryDirectory() as t:
            src=Path(t)/'in.raw';dst=Path(t)/'out.csv'
            a=tone(fs,7000,n,.2);b=tone(fs,f,n,.3)
            src.write_bytes(b''.join(x.to_bytes(3,'little',signed=True)+y.to_bytes(3,'little',signed=True) for x,y in zip(a,b)))
            result=replay(src,dst,fs,f,n,0,.05,.1,.1)
            self.assertEqual(result['invalid_blocks'],1)
            self.assertEqual(result['max_signal_residual'],.1)
            self.assertIn('signal_residual',dst.read_text())
