"""Optional 41-tap C99 mode, independent Remez/convolution reference."""
import ctypes as C
import math
import os
from pathlib import Path
import subprocess
import numpy as np
import pytest
from scipy.signal import remez, freqz, firwin
from native_workspace import native_workspace
from test_xterra_weighted_stream_v147 import ChainResult
from test_xterra_iq_decimator_v145 import Result

ROOT=Path(__file__).resolve().parent

def coefficients():
    h=remez(41,[0,15,55,240],[1,0],weight=[1,1],fs=480)
    return h/h.sum()

class TestShort:
    @pytest.fixture(scope="class", autouse=True)
    def native_library(self, request):
        with native_workspace() as (p, load):
            request.cls.lib = self.build_library(p, load)
            yield

    @staticmethod
    def build_library(p, load):
        (p/'size.c').write_text('#include "xterra_weighted_chain.h"\nunsigned size_d(void){return sizeof(xd_state);}\nunsigned size_c(void){return sizeof(xwc_state);}\n')
        subprocess.run([os.environ.get('CC','gcc'),'-O2','-std=c99','-Wall','-Wextra','-Werror','-ffp-contract=off','-DXD_EXPERIMENTAL_SHORT_FIR','-shared','-fPIC','-I',str(ROOT),str(p/'size.c'),*[str(ROOT/f) for f in ('xterra_iq_decimator.c','xterra_weighted_stream.c','xterra_weighted_chain.c')],'-o',str(p/'short.so')],check=True)
        l=load(p/'short.so');l.xd_init.argtypes=[C.c_void_p,C.c_uint32,C.c_uint32];l.xd_push.argtypes=[C.c_void_p,C.c_uint32,C.c_int,C.c_double,C.c_double,C.POINTER(Result)];l.xwc_init.argtypes=[C.c_void_p,C.c_uint32]+[C.c_double]*5;l.xwc_push.argtypes=[C.c_void_p,C.c_uint32,C.c_int,C.c_int32,C.c_int32,C.POINTER(ChainResult)]
        return l
    def state(self):
        s=(C.c_double*((self.lib.size_d()+7)//8))();assert self.lib.xd_init(s,480000,120000)==0;return s
    def push(self,s,n,z,ok=1):
        r=Result();rc=self.lib.xd_push(s,n&0xffffffff,ok,z.real,z.imag,C.byref(r));return rc,complex(r.i,r.q),r.center_sequence
    def test_convolution_and_wrap(self):
        rng=np.random.default_rng(148);z=rng.normal(size=2000)+1j*rng.normal(size=2000);y=np.convolve(z,coefficients());s=self.state();start=2**32-25
        for n,x in enumerate(z):
            rc,a,k=self.push(s,start+n,x)
            if n>=40 and n%4==3:
                assert rc==1 and k==(start+n-20)&0xffffffff
                assert abs(a-y[n])<1e-14
            else:assert (rc,a,k)==(0,0j,0)
    def test_faults(self):
        s=self.state()
        for n in range(80):self.push(s,n,100+1j)
        before=bytes(s);assert self.push(s,79,complex(float('nan'),0))[0]==3 and before==bytes(s)
        assert self.push(s,81,1j)[0]==4
        for n in range(82,124):assert self.push(s,n,1j)[0]==0
        rc,y,k=self.push(s,124,1j);assert rc==1 and k==104 and abs(y-1j)<1e-14
        assert self.push(s,125,1j,0)[0]==2
        for n in range(126,169):assert self.push(s,n,0j)[0]==0
        assert self.push(s,169,0j)==(1,0j,149)
    def test_weighted_chain_timing(self):
        for fs in (48000,96000):
            h=fs//480;w=2*math.pi*5123.4/fs;s=(C.c_double*((self.lib.size_c()+7)//8))();assert self.lib.xwc_init(s,fs,math.cos(w),math.sin(w),1e-5,.01,0)==0
            for start in (0,fs):
                valid=[]
                for j in range(50*h+1):
                    a=round(2**23*.006*math.cos(w*j));b=round(2**23*.3*math.cos(w*j));r=ChainResult();rc=self.lib.xwc_push(s,start+j,1,a,b,C.byref(r))
                    if rc==1:
                        valid.append(j);assert r.end_sequence==start+j and r.center_delay_x2==43*h-3;assert abs(r.i-.02)<1e-7
                    else:assert rc==(4 if start and j==0 else 0)
                assert valid==[46*h,50*h]
    def test_frequency_and_sizes(self):
        f=np.linspace(0,240,24001);_,z=freqz(coefficients(),worN=f,fs=480);db=20*np.log10(np.maximum(abs(z),1e-300));assert max(abs(db[f<=15]))<.017;assert max(db[f>=55])<-63;assert self.lib.size_d()==680;assert self.lib.size_c()==1104
    def test_modulated_full_chain(self):
        # Independently compute weighted LS and filter at each valid endpoint.
        for fs,mod in [(48000,10),(48000,115),(48000,475),(96000,485)]:
            h=fs//480;fc=5123.4;w=2*math.pi*fc/fs;t=np.arange(fs//2)/fs;c=np.cos(w*np.arange(len(t)));v=np.sin(w*np.arange(len(t)));env=.02*np.exp(2j*np.pi*mod*t)
            a=np.rint(2**23*(.4+.3*(env.real*c+env.imag*v))).astype(np.int32);b=np.rint(2**23*(-.4+.3*c)).astype(np.int32)
            weights=np.convolve(np.convolve(np.ones(h),np.ones(h)),np.ones(h))/h**3
            X=np.stack([np.ones(len(t)),c,v],axis=1);Y=np.stack([a,b],axis=1)/2**23;sw=np.sqrt(weights);z=[]
            for end in range(3*h,len(t),h):
                sl=slice(end-len(weights)+1,end+1);p=np.linalg.lstsq(X[sl]*sw[:,None],Y[sl]*sw[:,None],rcond=None)[0];q=p[1]+1j*p[2];z.append(q[0]/q[1])
            expected=np.convolve(z,coefficients())[43:len(z):4]
            s=(C.c_double*((self.lib.size_c()+7)//8))();assert self.lib.xwc_init(s,fs,math.cos(w),math.sin(w),1e-5,.01,0)==0
            out=[]
            for j,(aa,bb) in enumerate(zip(a,b)):
                r=ChainResult();rc=self.lib.xwc_push(s,j,1,int(aa),int(bb),C.byref(r))
                if rc==1:out.append(complex(r.i,r.q))
                else:assert rc==0
            np.testing.assert_allclose(out,expected,atol=3e-12,rtol=0)
