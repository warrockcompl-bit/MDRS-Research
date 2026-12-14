"""Independent convolution oracle and fault contract for optional C99 decimator."""
import ctypes as ct
import os
from pathlib import Path
import subprocess
import unittest
import numpy as np
from scipy.signal import firwin
from native_workspace import native_workspace

class State(ct.Structure):
    _fields_=[('i',ct.c_double*49),('q',ct.c_double*49)]+[(k,ct.c_uint32) for k in ('next','count','phase','last','have_last','input_mhz')]
class Result(ct.Structure):
    _fields_=[('i',ct.c_double),('q',ct.c_double),('center_sequence',ct.c_uint32)]
def build(path, *, load=ct.CDLL):
    root=Path(__file__).parent
    subprocess.run([os.environ.get('XR_CC','gcc'),'-std=c99','-O2','-Wall','-Wextra','-Werror','-ffp-contract=off','-shared','-fPIC',str(root/'xterra_iq_decimator.c'),'-o',str(path)],check=True)
    l=load(str(path));l.xd_init.argtypes=[ct.POINTER(State),ct.c_uint32,ct.c_uint32];l.xd_init.restype=ct.c_int
    l.xd_reset.argtypes=[ct.POINTER(State)];l.xd_reset.restype=None
    l.xd_push.argtypes=[ct.POINTER(State),ct.c_uint32,ct.c_int,ct.c_double,ct.c_double,ct.POINTER(Result)];l.xd_push.restype=ct.c_int
    return l
def init(l):
    s=State();assert l.xd_init(ct.byref(s),480000,120000)==0;return s
def push(l,s,n,z,ok=1):
    r=Result();rc=l.xd_push(ct.byref(s),n&0xffffffff,ok,z.real,z.imag,ct.byref(r));return rc,complex(r.i,r.q),r.center_sequence

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build_dir, load = cls.enterClassContext(native_workspace())
        cls.l = build(build_dir/'d.so', load=load)

    def test_convolution(self):
        z=np.random.default_rng(145).normal(size=2000)+1j*np.random.default_rng(146).normal(size=2000)
        oracle=np.convolve(z,firwin(49,35,fs=480,window=('kaiser',5.65)))
        s=init(self.l)
        for n,x in enumerate(z):
            rc,y,k=push(self.l,s,n,x)
            if n>=48 and n%4==3:
                self.assertEqual((rc,k),(1,n-24));self.assertLess(abs(y-oracle[n]),1e-14)
            else:self.assertEqual((rc,y,k),(0,0j,0))
    def test_constant(self):
        s=init(self.l)
        for n in range(300):
            rc,y,k=push(self.l,s,n,complex(.03,-.8))
            if rc==1:self.assertLess(abs(y-complex(.03,-.8)),1e-15)
    def test_gap_and_stale(self):
        s=init(self.l)
        for n in range(80):push(self.l,s,n,100+20j)
        old=bytes(s);self.assertEqual(push(self.l,s,79,complex(float('nan'),0)),(3,0j,0));self.assertEqual(bytes(s),old)
        self.assertEqual(push(self.l,s,81,1+2j),(4,0j,0));self.assertEqual(s.count,1)
        for n in range(82,132):self.assertEqual(push(self.l,s,n,1+2j)[0],0)
        rc,y,k=push(self.l,s,132,1+2j);self.assertEqual((rc,k),(1,108));self.assertLess(abs(y-(1+2j)),1e-14)
    def test_invalid(self):
        for z,ok in [(complex(float('nan'),0),1),(complex(0,float('inf')),1),(1e13+0j,1),(1j,0)]:
            s=init(self.l)
            for n in range(80):push(self.l,s,n,100+0j)
            self.assertEqual(push(self.l,s,80,z,ok),(2,0j,0));self.assertEqual(s.count,0)
            for n in range(81,132):self.assertEqual(push(self.l,s,n,0j)[0],0)
            self.assertEqual(push(self.l,s,132,0j),(1,0j,108))
    def test_wrap(self):
        s=init(self.l);start=0xffffffe0
        for n in range(52):rc,y,k=push(self.l,s,start+n,.5j)
        self.assertEqual((rc,k),(1,(start+51-24)&0xffffffff));self.assertAlmostEqual(y.imag,.5)
    def test_configuration(self):
        s=init(self.l);push(self.l,s,5,2j);before=bytes(s)
        for a,b in [(0,0),(480000,120001),(480001,120000),(1,0)]:
            self.assertEqual(self.l.xd_init(ct.byref(s),a,b),-1);self.assertEqual(bytes(s),before)
        self.l.xd_reset(ct.byref(s));self.assertEqual((s.count,s.have_last,s.input_mhz),(0,0,480000))
    def test_raw_pcm_alias_and_passband(self):
        from xterra_iq_decimation_audit import replay
        from test_xterra_ref_stream import build as build_demod
        build_dir, load = self.enterContext(native_workspace())
        l=build_demod(build_dir/'raw.so',os.environ.get('XR_CC','gcc'), load=load)
        for f in (10,115,475):
            with self.subTest(f=f):
                r=replay(l,self.l,48000,5000,f)
                self.assertEqual(r['invalid'],[0,0])
                a,b=r['standard']['rms'],r['filtered']['rms']
                if f==10:self.assertGreater(b/.02,.99)
                elif f==115:self.assertLess(b/a,.01)
                else:self.assertGreater(b/a,.8) # Alias already present at 480 Hz.
    def test_pass_stop_response(self):
        h=firwin(49,35,fs=480,window=('kaiser',5.65));f=np.linspace(0,240,24001)
        response=np.abs(np.exp(-2j*np.pi*f[:,None]*np.arange(49)/480)@h)
        self.assertGreater(response[f<=15].min(),.995);self.assertLess(response[f>=60].max(),.001)
if __name__=='__main__':unittest.main()
