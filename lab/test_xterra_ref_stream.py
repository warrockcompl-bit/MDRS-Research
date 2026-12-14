"""Host parity and negative tests for the experimental C99 streaming core."""
import ctypes as ct
import math
import os
from pathlib import Path
import subprocess
import unittest
from native_workspace import native_workspace
from xterra_adc_reference import ReferenceDemodulator
from test_xterra_adc_reference import wave

class Stats(ct.Structure):
    _fields_=[(k,ct.c_double) for k in ('x','xx','xc','xs','origin')]
class State(ct.Structure):
    _fields_=[(k,ct.c_double) for k in ('wc','ws','floor2','ref_limit2','signal_limit2','c','s','mc','ms','cc','ss','cs')]+ [('target',Stats),('ref',Stats)]+[(k,ct.c_uint32) for k in ('block','count','last','have_last','bad')]
class Result(ct.Structure):
    _fields_=[(k,ct.c_double) for k in ('i','q','ref_power','ref_residual_power','signal_residual_power')]+[('reason',ct.c_uint32)]
def build(dest,cc='gcc', *, load=ct.CDLL):
    subprocess.run([cc,'-std=c99','-Wall','-Wextra','-Werror','-O2','-ffp-contract=off','-shared','-fPIC',str(Path(__file__).with_name('xterra_ref_stream.c')),'-o',str(dest)],check=True)
    lib=load(str(dest));lib.xr_init.argtypes=[ct.POINTER(State),ct.c_uint32]+[ct.c_double]*5;lib.xr_init.restype=ct.c_int
    lib.xr_push.argtypes=[ct.POINTER(State),ct.c_uint32,ct.c_int,ct.c_int32,ct.c_int32,ct.POINTER(Result)];lib.xr_push.restype=ct.c_int
    lib.xr_reset.argtypes=[ct.POINTER(State)];lib.xr_reset.restype=None
    return lib

def init(lib,fs=48000,f=5000,n=400,floor=.05,rl=.1,sl=0):
    if not 0<2*f<fs or n*f<2*fs: raise ValueError('invalid nominal capture metadata')
    s=State();w=math.tau*f/fs
    if lib.xr_init(ct.byref(s),n,math.cos(w),math.sin(w),floor,rl,sl):raise ValueError('invalid configuration')
    return s

def feed(lib,s,a,b,start=0):
    r=Result();rc=0
    for k,(x,y) in enumerate(zip(a,b,strict=True)):rc=lib.xr_push(ct.byref(s),(start+k)&0xffffffff,1,x,y,ct.byref(r))
    return rc,r

class StreamTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build_dir, load = cls.enterClassContext(native_workspace());cls.lib=build(cls.build_dir/'stream.so',os.environ.get('XR_CC','gcc'), load=load)

    def test_parity_grid(self):
        for fs in (48000,96000,192000):
            for f in (5000,8000,10000,15000):
                for drift in (0,.1,-1,5,-5,20):
                    n=fs//120;py=ReferenceDemodulator(fs,f,n,.05,.1);s=init(self.lib,fs,f,n)
                    for k in range(3):
                        start=k*n;a=wave(fs,f+drift,n,start);b=wave(fs,f+drift,n,start,i=.3,q=.2)
                        p=py.fit(a,b,start);rc,r=feed(self.lib,s,a,b,start)
                        self.assertEqual(rc,1 if p['quality_ok'] else 2)
                        if rc==1:self.assertLess(abs(complex(r.i,r.q)-complex(p['i'],p['q'])),1e-9)
    def test_signal_gate(self):
        a=wave(48000,5000,400,dc=0);b=wave(48000,5000,400,i=.3,q=.2)
        a=[x+y for x,y in zip(a,wave(48000,7000,400,i=.2,q=0,dc=0))]
        self.assertEqual(feed(self.lib,init(self.lib),a,b)[0],1)
        rc,r=feed(self.lib,init(self.lib,sl=.1),a,b);self.assertEqual((rc,r.reason),(2,5))
    def test_bad_reference(self):
        a=wave(48000,5000,400);b=wave(48000,7000,400,i=.3,q=.2)
        rc,r=feed(self.lib,init(self.lib),a,b);self.assertEqual(rc,2);self.assertIn(r.reason,(3,4))
    def test_weak_reference(self):
        rc,r=feed(self.lib,init(self.lib),[0]*400,[0]*400);self.assertEqual((rc,r.reason),(2,3))
    def test_rail_and_recovery(self):
        s=init(self.lib);a=wave(48000,5000,400);b=a.copy();b[12]=8388607
        rc,r=feed(self.lib,s,a,b);self.assertEqual((rc,r.reason),(2,1));self.assertEqual(feed(self.lib,s,a,a,400)[0],1)
    def test_gap_and_stale(self):
        s=init(self.lib);r=Result();self.assertEqual(self.lib.xr_push(ct.byref(s),10,1,0,0,ct.byref(r)),0)
        before=bytes(s);self.assertEqual(self.lib.xr_push(ct.byref(s),10,1,0,0,ct.byref(r)),3);self.assertEqual(bytes(s),before)
        self.assertEqual(self.lib.xr_push(ct.byref(s),12,1,0,0,ct.byref(r)),4);self.assertEqual(s.count,1)
        a=wave(48000,5000,400);self.lib.xr_reset(ct.byref(s));self.assertEqual(feed(self.lib,s,a,a,500)[0],1)
    def test_sequence_wrap(self):
        a=wave(48000,5000,400);self.assertEqual(feed(self.lib,init(self.lib),a,a,0xffffffff-100)[0],1)
    def test_explicit_invalid(self):
        s=init(self.lib);r=Result();self.assertEqual(self.lib.xr_push(ct.byref(s),0,0,0,0,ct.byref(r)),0)
        rc,r=feed(self.lib,s,[0]*399,[0]*399,1);self.assertEqual((rc,r.reason),(2,1))
    def test_configuration(self):
        s=init(self.lib);before=bytes(s)
        for n,c,v,f,r,l in [(7,0,1,.05,.1,0),(400,0,2,.05,.1,0),(400,0,1,0,.1,0),(400,0,1,.05,.1,float('nan')),(8,.99,math.sqrt(1-.99**2),.05,.1,0)]:
            self.assertEqual(self.lib.xr_init(ct.byref(s),n,c,v,f,r,l),-1);self.assertEqual(bytes(s),before)
    def test_high_dc_weak_reference(self):
        a=wave(48000,5000,400,i=.0001,q=.00002,dc=.9);b=wave(48000,5000,400,i=.0003,q=.0002,dc=.8)
        p=ReferenceDemodulator(48000,5000,400,1e-5,.1).fit(a,b,0);rc,r=feed(self.lib,init(self.lib,floor=1e-5),a,b)
        self.assertEqual(rc,1);self.assertLess(abs(complex(r.i,r.q)-complex(p['i'],p['q'])),1e-9)
    def test_long_block(self):
        n=65536;fs=192000;f=15000;a=wave(fs,f,n);b=wave(fs,f,n,i=.3,q=.2)
        rc,r=feed(self.lib,init(self.lib,fs,f,n),a,b);self.assertEqual(rc,1);self.assertLess(abs(complex(r.i,r.q)-complex(.21,-.13)/complex(.3,.2)),1e-6)
if __name__=='__main__':unittest.main()
