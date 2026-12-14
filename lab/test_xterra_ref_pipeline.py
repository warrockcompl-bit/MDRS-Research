"""Synthetic host integration checks for the complete reference-to-DSP path."""
import ctypes as ct
import math
import os
from pathlib import Path
import subprocess
import unittest
from native_workspace import native_workspace
from mis_input_audit import Input, Result as Detection, adapter
from test_xterra_ref_stream import State, Result, wave
from xterra_adc_reference import ReferenceDemodulator

class Pipeline(ct.Structure):
    _fields_=[('demod',State),('detector',Input),('block_sequence',ct.c_uint32)]
class Output(ct.Structure):
    _fields_=[('ratio',Result),('detection',Detection),('dsp_status',ct.c_int)]

class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build_dir, load = cls.enterClassContext(native_workspace());root=Path(__file__).parent;dest=cls.build_dir/'pipeline.so'
        subprocess.run([os.environ.get('XR_CC','gcc'),'-std=c99','-O2','-DMIS_EMBEDDED','-Wall','-Wextra','-Werror','-ffp-contract=off','-shared','-fPIC',*[str(root/x) for x in ('xterra_ref_stream.c','xterra_ref_pipeline.c','mis_stream.c','mis_input.c')],'-o',str(dest)],check=True)
        cls.lib=load(dest);l=cls.lib
        l.xr_pipeline_init.argtypes=[ct.POINTER(Pipeline)]+[ct.c_uint32]*3+[ct.c_double]*5+[ct.c_uint32]+[ct.c_float]*3;l.xr_pipeline_init.restype=ct.c_int
        l.xr_pipeline_push.argtypes=[ct.POINTER(Pipeline),ct.c_uint32,ct.c_int,ct.c_int32,ct.c_int32,ct.POINTER(Output)];l.xr_pipeline_push.restype=ct.c_int
        l.xr_pipeline_reset.argtypes=[ct.POINTER(Pipeline)];l.xr_pipeline_reset.restype=None
        cls.base=adapter(cls.build_dir/'base.so', load=load)

    def init(self,p,cal=120000,f=5000,osc=5000,block=400,threshold=.02):
        w=math.tau*osc/48000
        return self.lib.xr_pipeline_init(ct.byref(p),48000,f,block,math.cos(w),math.sin(w),.05,.1,0,cal,1,0,threshold)
    def test_rate_and_oscillator_validation(self):
        p=Pipeline();self.assertEqual(self.init(p),0);before=bytes(p)
        for kw in ({'cal':119999},{'osc':8000},{'block':401},{'f':24000},{'threshold':-1}):
            self.assertEqual(self.init(p,**kw),-1);self.assertEqual(bytes(p),before)
    def test_reinit_changes_cached_basis_and_clears_history(self):
        p=Pipeline();self.assertEqual(self.init(p),0);o=Output()
        self.lib.xr_pipeline_push(ct.byref(p),123,1,12345,67890,ct.byref(o))
        self.assertEqual(p.demod.count,1)
        self.assertEqual(self.init(p,f=8000,osc=8000),0)
        fresh=Pipeline();self.assertEqual(self.init(fresh,f=8000,osc=8000),0)
        self.assertEqual(p.demod.count,0);self.assertEqual(p.demod.have_last,0)
        a=wave(48000,8000,400);b=wave(48000,8000,400,i=.3,q=.2);r=Output()
        for j,(x,y) in enumerate(zip(a,b)):
            rc=self.lib.xr_pipeline_push(ct.byref(p),j,1,x,y,ct.byref(o))
            rc2=self.lib.xr_pipeline_push(ct.byref(fresh),j,1,x,y,ct.byref(r))
            self.assertEqual(rc,rc2)
        self.assertEqual(rc,1)
        self.assertEqual(tuple(getattr(o.ratio,k) for k,_ in Result._fields_),tuple(getattr(r.ratio,k) for k,_ in Result._fields_))
    def test_synthetic_end_to_end(self):
        p=Pipeline();self.assertEqual(self.init(p),0);base=Input();self.assertEqual(self.base.mis_input_init(ct.byref(base),120000,120000,1,0,.02),0)
        d=ReferenceDemodulator(48000,5000,400,.05,.1);o=Output();r=Detection();alarms=0
        for k in range(400):
            start=k*400;i=.2*math.exp(-((k-260)/25)**2);a=wave(48000,5001,400,start,i=i,q=.04,dc=.1);b=wave(48000,5001,400,start,i=.3,q=0,dc=.05)
            if k==100:b[15]=8388607
            ref=d.fit(a,b,start)
            for j,(x,y) in enumerate(zip(a,b)):
                rc=self.lib.xr_pipeline_push(ct.byref(p),start+j,1,x,y,ct.byref(o))
                if j<399:self.assertEqual(rc,0)
            self.assertEqual(rc,1 if ref['quality_ok'] else 2)
            st=self.base.mis_input_push(ct.byref(base),k,ref['quality_ok'],ref['i'] or 0,ref['q'] or 0,ct.byref(r))
            self.assertEqual((o.dsp_status,o.detection.alarm,o.detection.flags),(st,r.alarm,r.flags))
            self.assertLess(abs(o.detection.score-r.score),1e-6);alarms+=r.alarm
        self.assertGreater(alarms,0)
    def test_gap_resets_both_layers(self):
        p=Pipeline();self.assertEqual(self.init(p),0);o=Output();a=wave(48000,5000,400)
        for k in range(50):
            for j,x in enumerate(a):rc=self.lib.xr_pipeline_push(ct.byref(p),k*400+j,1,x,x,ct.byref(o))
        self.assertEqual(o.dsp_status,3)
        self.assertEqual(self.lib.xr_pipeline_push(ct.byref(p),20001,1,a[0],a[0],ct.byref(o)),4)
        self.assertEqual(p.demod.count,1);self.assertEqual(p.detector.dsp.count,0)
        for j,x in enumerate(a[1:],1):rc=self.lib.xr_pipeline_push(ct.byref(p),20001+j,1,x,x,ct.byref(o))
        self.assertEqual((rc,o.dsp_status,o.detection.alarm),(1,2,0))
        self.lib.xr_pipeline_reset(ct.byref(p));self.assertEqual(p.demod.count,0);self.assertEqual(p.detector.dsp.count,0)
if __name__=='__main__':unittest.main()
