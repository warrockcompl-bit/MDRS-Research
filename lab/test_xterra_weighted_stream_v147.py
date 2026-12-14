import ctypes as C
import math
import os
from pathlib import Path
import subprocess
import unittest
import numpy as np
from scipy.signal import firwin
from native_workspace import native_workspace
from xterra_weighted_decimation import weighted_iq

ROOT=Path(__file__).resolve().parent
class Result(C.Structure):
    _fields_=[(k,C.c_double) for k in ('i','q','ref_power','ref_residual_power','signal_residual_power')]+[('reason',C.c_uint32)]
class XDResult(C.Structure):
    _fields_=[('i',C.c_double),('q',C.c_double),('center_sequence',C.c_uint32)]
class ChainResult(C.Structure):
    _fields_=[("i",C.c_double),("q",C.c_double),("end_sequence",C.c_uint32),("center_delay_x2",C.c_uint32),("reason",C.c_uint32)]
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.configure_native(*cls.enterClassContext(native_workspace()))

    @classmethod
    def configure_native(cls, p, load):
        (p/'wrap.c').write_text('''#include "xterra_weighted_stream.h"
#include "xterra_iq_decimator.h"
#include "xterra_weighted_chain.h"
#include <stddef.h>
size_t size_chain(void){return sizeof(xwc_state);}
size_t size_w(void){return sizeof(xw_state);} size_t size_d(void){return sizeof(xd_state);}
/* Batch adapter for test speed; no production acquisition code. */
unsigned batch(xw_state*s,unsigned start,const int32_t*a,const int32_t*b,unsigned n,xr_result*out,unsigned*ends,int*status){unsigned k=0;for(unsigned j=0;j<n;j++){xr_result r;int rc=xw_push(s,start+j,1,a[j],b[j],&r);if(rc==XR_VALID||rc==XR_INVALID){out[k]=r;ends[k]=start+j;status[k++]=rc;}}return k;}
''')
        so=p/'test.so';subprocess.run([os.environ.get('CC','gcc'),'-std=c99','-O2','-ffp-contract=off','-Wall','-Wextra','-Werror','-shared','-fPIC','-I',str(ROOT),str(p/'wrap.c'),str(ROOT/'xterra_weighted_stream.c'),str(ROOT/'xterra_iq_decimator.c'),str(ROOT/'xterra_weighted_chain.c'),'-o',str(so)],check=True)
        l=cls.lib=load(so); l.size_w.restype=l.size_d.restype=l.size_chain.restype=C.c_size_t
        l.xwc_init.argtypes=[C.c_void_p,C.c_uint32]+[C.c_double]*5
        l.xwc_push.argtypes=[C.c_void_p,C.c_uint32,C.c_int,C.c_int32,C.c_int32,C.POINTER(ChainResult)]
        l.xw_init.argtypes=[C.c_void_p,C.c_uint32]+[C.c_double]*5
        l.xw_push.argtypes=[C.c_void_p,C.c_uint32,C.c_int,C.c_int32,C.c_int32,C.POINTER(Result)]
        l.xw_reset.argtypes=[C.c_void_p];l.xd_init.argtypes=[C.c_void_p,C.c_uint32,C.c_uint32]
        l.xd_push.argtypes=[C.c_void_p,C.c_uint32,C.c_int,C.c_double,C.c_double,C.POINTER(XDResult)]
        l.batch.argtypes=[C.c_void_p,C.c_uint32,C.POINTER(C.c_int32),C.POINTER(C.c_int32),C.c_uint,C.POINTER(Result),C.POINTER(C.c_uint),C.POINTER(C.c_int)];l.batch.restype=C.c_uint

    def state(self,fs=48000,fc=5000,floor=1e-5,rl=.01,sl=0):
        s=(C.c_double*((self.lib.size_w()+7)//8))();w=2*math.pi*fc/fs
        self.assertEqual(self.lib.xw_init(s,fs,math.cos(w),math.sin(w),floor,rl,sl),0);return s
    def batch(self,s,a,b,start=0):
        a=np.ascontiguousarray(a,dtype=np.int32);b=np.ascontiguousarray(b,dtype=np.int32);n=len(a);o=(Result*n)();e=(C.c_uint*n)();st=(C.c_int*n)();k=self.lib.batch(s,start,a.ctypes.data_as(C.POINTER(C.c_int32)),b.ctypes.data_as(C.POINTER(C.c_int32)),n,o,e,st);return np.array(e[:k]),np.array(st[:k]),list(o[:k])
    def push(self,s,seq,a=0,b=100,ok=1):
        o=Result();rc=self.lib.xw_push(s,seq,ok,a,b,C.byref(o));return rc,o
    def signals(self,fs,fc,n,mod=10,dc=.4):
        t=np.arange(n)/fs;c=np.cos(2*np.pi*fc*t);v=np.sin(2*np.pi*fc*t);env=.02*np.exp(2j*np.pi*mod*t);return tuple(np.rint(2**23*x).astype(np.int32) for x in (dc+.3*(env.real*c+env.imag*v),-dc+.3*c))
    def test_weights_exact(self):
        for h in (100,200):
            a=np.convolve(np.convolve(np.ones(h,dtype=np.int64),np.ones(h,dtype=np.int64)),np.ones(h,dtype=np.int64));a=np.pad(a,(0,2))
            for l in range(h):
                w0=(l+1)*(l+2)//2;k=h-1-l;w2=k*(k-1)//2;self.assertEqual([w0,h*h-w0-w2,w2],a[l::h].tolist())
    def test_svd_moments(self):
        for fs,fc in [(48000,5123.4),(96000,14987.3),(48000,960),(96000,46999)]:
            with self.subTest(fs=fs,fc=fc):
                h=fs//480;n=15*h+1;a,b=self.signals(fs,fc,n);t=np.arange(n)/fs;X=np.stack([np.ones(n),np.cos(2*np.pi*fc*t),np.sin(2*np.pi*fc*t)],axis=1);w=np.convolve(np.convolve(np.ones(h),np.ones(h)),np.ones(h));w/=w.sum();sw=np.sqrt(w);ends,st,out=self.batch(self.state(fs,fc),a,b);np.testing.assert_array_equal(ends,np.arange(3*h,n,h));self.assertTrue(np.all(st==1))
                for e,r in zip(ends,out):
                    sl=slice(e-len(w)+1,e+1);Y=np.stack([a[sl],b[sl]],axis=1)/2**23;fit=np.linalg.lstsq(X[sl]*sw[:,None],Y*sw[:,None],rcond=None)[0];z=fit[1]+1j*fit[2];res=np.sum(w[:,None]*(Y-X[sl]@fit)**2,axis=0);self.assertAlmostEqual(abs(complex(r.i,r.q)-z[0]/z[1]),0,delta=3e-12);np.testing.assert_allclose([r.signal_residual_power,r.ref_residual_power],res,atol=3e-14,rtol=0)
    def test_full_chain_matches_python(self):
        # Existing xd output convention is 52nd valid input, not 49th.
        # Shift Python input by 3 hops to match physical output centers.
        for fs,fc,mod in [(48000,5000,475),(48000,5123.4,10),(96000,14987.3,485)]:
            with self.subTest(fs=fs,fc=fc,mod=mod):
                h=fs//480;a,b=self.signals(fs,fc,fs,mod);e,st,out=self.batch(self.state(fs,fc),a,b);self.assertTrue(np.all(st==1));d=(C.c_double*((self.lib.size_d()+7)//8))();self.assertEqual(self.lib.xd_init(d,480000,120000),0);actual=[];centers=[]
                for k,r in enumerate(out):
                    o=XDResult();status=self.lib.xd_push(d,k,1,r.i,r.q,C.byref(o));
                    if status==1:actual.append(complex(o.i,o.q));centers.append((int(e[k])-24*h-1.5*(h-1))/fs)
                tm,expected=weighted_iq(a[3*h:],b[3*h:],fs,fc);np.testing.assert_allclose(centers,tm+3*h/fs,atol=1e-14,rtol=0);np.testing.assert_allclose(actual,expected,atol=3e-12,rtol=0)
                if mod>400:self.assertLess(np.sqrt(np.mean(np.abs(actual)**2)),1e-7)
    def test_gap_stale_invalid_and_wrap(self):
        s=self.state();a,b=self.signals(48000,5000,650);start=2**32-50;e,st,o=self.batch(s,a[:301],b[:301],start);self.assertEqual(st.tolist(),[1]);before=bytes(s);self.assertEqual(self.push(s,(start+300)&0xffffffff)[0],3);self.assertEqual(bytes(s),before)
        self.assertEqual(self.push(s,500,0,100)[0],4);self.assertEqual(self.push(s,501,8388607,100)[0],2);e,st,o=self.batch(s,a[:301],b[:301],502);self.assertEqual(e.tolist(),[802]);self.assertEqual(st.tolist(),[1]);self.lib.xw_reset(s);e,st,o=self.batch(s,a[:301],b[:301],1);self.assertEqual(st.tolist(),[1])
    def test_gates(self):
        a,b=self.signals(48000,5000,301);zero=np.zeros_like(b)
        for s,x,y,reason in [(self.state(),a,zero,3),(self.state(floor=.5),a,b,3),(self.state(rl=.001),a,b+np.where(np.arange(len(b))%2,100000,-100000),4),(self.state(sl=.001),a+np.where(np.arange(len(a))%2,100000,-100000),b,5),(self.state(rl=1e-12),a,b,6)]:
            e,st,o=self.batch(s,x,y);self.assertEqual(st.tolist(),[2]);self.assertEqual(o[0].reason,reason);self.assertEqual(o[0].i,0)
    def test_config(self):
        s=self.state();before=bytes(s)
        for fs,wc,ws,floor,rl,sl in [(44100,.8,.6,.1,.1,0),(48000,1,0,.1,.1,0),(48000,.8,.6,float('nan'),.1,0),(48000,.8,.6,.1,1e-200,0),(48000,.8,.6,.1,.1,1e-200)]:
            self.assertEqual(self.lib.xw_init(s,fs,wc,ws,floor,rl,sl),-1);self.assertEqual(bytes(s),before)
    def test_integrated_chain_discontinuities(self):
        fs=48000;fc=5000;w=2*math.pi*fc/fs;h=100
        s=(C.c_double*((self.lib.size_chain()+7)//8))();self.assertEqual(self.lib.xwc_init(s,fs,math.cos(w),math.sin(w),1e-5,.01,0),0)
        a,b=self.signals(fs,fc,7000,0);o=ChainResult()
        def run(start):
            valid=[]
            for j,(x,y) in enumerate(zip(a,b)):
                rc=self.lib.xwc_push(s,(start+j)&0xffffffff,1,int(x),int(y),C.byref(o))
                if rc==1:
                    self.assertEqual(o.end_sequence,(start+j)&0xffffffff);self.assertEqual(o.center_delay_x2,51*h-3);self.assertAlmostEqual(o.i,.02,delta=1e-7);valid.append(j)
                elif j!=0:self.assertEqual(rc,0)
            self.assertEqual(valid,list(range(54*h,len(a),4*h)))
        run(2**32-5000)
        self.assertEqual(self.lib.xwc_push(s,3000,0,0,0,C.byref(o)),2);self.assertEqual(o.reason,1)
        run(3001)
        before=bytes(s);self.assertEqual(self.lib.xwc_push(s,10000,1,0,0,C.byref(o)),3);self.assertEqual(bytes(s),before)
        # Gap on a valid input must immediately invalidate FIR history.
        self.assertEqual(self.lib.xwc_push(s,12000,1,int(a[0]),int(b[0]),C.byref(o)),4)
        for j in range(1,54*h):self.assertEqual(self.lib.xwc_push(s,12000+j,1,int(a[j]),int(b[j]),C.byref(o)),0)
        self.assertEqual(self.lib.xwc_push(s,12000+54*h,1,int(a[54*h]),int(b[54*h]),C.byref(o)),1)
    def test_prefix_and_long_constant(self):
        fs=48000;fc=5123.4;a,b=self.signals(fs,fc,fs*4,mod=0);s=self.state(fs,fc);e,st,o=self.batch(s,a,b);self.assertTrue(np.all(st==1));z=np.array([complex(r.i,r.q) for r in o]);self.assertLess(np.max(abs(z-.02)),1e-7);s=self.state(fs,fc);e2,st2,o2=self.batch(s,a[:12345],b[:12345]);np.testing.assert_array_equal(z[:len(o2)],[complex(r.i,r.q) for r in o2])

if __name__=='__main__':unittest.main()
