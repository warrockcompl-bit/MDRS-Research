"""Regression for actual boundary defects; synthetic data, no device access."""
import ctypes as ct
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import test_xterra_ref_pipeline as pipeline
from native_workspace import native_workspace
from test_xterra_ref_stream import wave, build, init, Result
from xterra_adc_bridge import Demodulator, replay as mono
from xterra_adc_reference import ReferenceDemodulator, replay as stereo
from field_validation import assess, upper
from test_field_validation import fixture

class BoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pipeline.PipelineTests.setUpClass.__func__(cls)
    def fresh(self):
        p=pipeline.Pipeline();self.assertEqual(pipeline.PipelineTests.init(self,p),0);return p
    def poison(self,o):
        o.ratio.i=123;o.ratio.reason=5;o.detection.score=77;o.detection.alarm=1;o.detection.flags=7;o.detection.missing=9;o.dsp_status=3
    def cleared(self,o):
        self.assertEqual((o.ratio.i,o.ratio.reason,o.detection.score,o.detection.alarm,o.detection.flags,o.detection.missing,o.dsp_status),(0,0,0,0,0,0,0))
    def test_direct_pipeline_wait_stale_gap_error_clear(self):
        p=self.fresh();o=pipeline.Output()
        for seq,rc in [(0,0),(0,3),(2,4)]:
            self.poison(o);self.assertEqual(self.lib.xr_pipeline_push(ct.byref(p),seq,1,100,100,ct.byref(o)),rc);self.cleared(o)
        self.poison(o);self.assertEqual(self.lib.xr_pipeline_push(None,3,1,0,0,ct.byref(o)),-1);self.cleared(o)
    def test_direct_pipeline_immediate_fault_and_stale(self):
        for ok,x in [(0,100),(1,8388607),(1,-8388608)]:
            p=self.fresh();o=pipeline.Output();p.detector.dsp.count=193
            self.lib.xr_pipeline_push(ct.byref(p),0,1,100,100,ct.byref(o))
            before=bytes(p);self.assertEqual(self.lib.xr_pipeline_push(ct.byref(p),0,ok,x,100,ct.byref(o)),3);self.assertEqual(bytes(p),before)
            self.assertEqual(self.lib.xr_pipeline_push(ct.byref(p),1,ok,x,100,ct.byref(o)),0)
            self.assertEqual((p.detector.dsp.count,p.demod.bad),(0,1));self.cleared(o)
            for seq in range(2,400):rc=self.lib.xr_pipeline_push(ct.byref(p),seq,1,100,100,ct.byref(o))
            self.assertEqual((rc,o.ratio.reason,o.dsp_status),(2,1,1))
    def test_mis_input_error_clears(self):
        out=pipeline.Detection();out.score=10;out.alarm=1;out.flags=7;out.missing=8
        self.assertEqual(self.base.mis_input_push(None,0,1,0,0,ct.byref(out)),-1)
        self.assertEqual((out.score,out.alarm,out.flags,out.missing),(0,0,0,0))
    def test_stream_clears_nonblock(self):
        with native_workspace() as (t, load):
            lib=build(t/'s.so',os.environ.get('XR_CC','gcc'), load=load);s=init(lib);o=Result()
            for seq,rc in [(0,0),(0,3),(2,4)]:
                o.i=42;o.reason=5
                self.assertEqual(lib.xr_push(ct.byref(s),seq,1,10,10,ct.byref(o)),rc)
                self.assertEqual((o.i,o.reason),(0,0))

class ReplayTests(unittest.TestCase):
    def test_distinct_ctime_views_preserve_change_detection(self):
        for channels in (1, 2):
            for changed in (False, True):
                with self.subTest(channels=channels, changed=changed), tempfile.TemporaryDirectory() as t:
                    src, dst = Path(t)/'in.raw', Path(t)/'out.csv'
                    src.write_bytes(bytes(400*3*channels))
                    path_stat = src.stat()
                    fields = {name: getattr(path_stat, name) for name in (
                        'st_mode', 'st_dev', 'st_ino', 'st_size', 'st_mtime_ns',
                    )}
                    opened = SimpleNamespace(**fields, st_ctime_ns=path_stat.st_ctime_ns + 100)
                    finished = SimpleNamespace(**fields, st_ctime_ns=opened.st_ctime_ns + 100*changed)
                    if channels == 1:
                        replay, args = mono, (48000, 5000, 400, 1, 0)
                    else:
                        replay, args = stereo, (48000, 5000, 400, 0, .05, .1)
                    with patch('xterra_adc_bridge.os.fstat', side_effect=[opened, finished]):
                        if changed:
                            with self.assertRaisesRegex(ValueError, 'input changed during replay'):
                                replay(src, dst, *args)
                        else:
                            self.assertEqual(replay(src, dst, *args)['blocks'], 1)
                    self.assertEqual(dst.exists(), not changed)

    def test_same_size_edit_rejected_both(self):
        for channels in (1,2):
            with self.subTest(channels=channels),tempfile.TemporaryDirectory() as t:
                src=Path(t)/'in.raw';dst=Path(t)/'out.csv'
                src.write_bytes(bytes(400*3*channels));original=Demodulator.fit
                def changed(self,samples,start):
                    result=original(self,samples,start)
                    with src.open('r+b') as f:f.write(b'\x01')
                    # deterministic distinct mtime even on coarse filesystems
                    st=src.stat();os.utime(src,ns=(st.st_atime_ns,st.st_mtime_ns+2_000_000_000))
                    return result
                with patch.object(Demodulator,'fit',changed),self.assertRaises(ValueError):
                    if channels==1:mono(src,dst,48000,5000,400,1,0)
                    else:stereo(src,dst,48000,5000,400,0,.05,.1)
                self.assertFalse(dst.exists());self.assertEqual(list(Path(t).iterdir()),[src])
    def test_channel_type_and_floor(self):
        with self.assertRaises(ValueError):mono('a','b',48000,5000,400,True,0)
        with self.assertRaises(ValueError):mono('a','b',48000,5000,400,1,False)
        with self.assertRaises(ValueError):ReferenceDemodulator(48000,5000,400,1e-10,.1)

class ValidationTests(unittest.TestCase):
    def test_ambiguous_json_and_bool_schema(self):
        p,c,h=fixture()
        for bad in [p.replace(b'"schema": 1',b'"schema": 0, "schema": 1'),p.replace(b'"schema": 1',b'"schema": true')]:
            with self.assertRaises(ValueError):assess(bad,c,hashlib.sha256(bad).hexdigest())
    def test_incomplete_optional_csv(self):
        p,c,h=fixture();c=c.replace('configuration,truth,response','configuration,truth,response,notes',1)
        with self.assertRaises(ValueError):assess(p,c,h)
    def test_noninteger_counts(self):
        for k,n in [(True,10),(1,10.5),(1.5,10)]:
            with self.assertRaises(ValueError):upper(k,n,.05)

if __name__=='__main__':unittest.main()
