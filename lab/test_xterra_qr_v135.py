"""Synthetic qualification of optional online QR; independent NumPy SVD oracle."""
import ctypes as ct
import math
import os
from pathlib import Path
import random
import subprocess
import unittest
import numpy as np
from native_workspace import native_workspace
from test_xterra_ref_stream import Result, State, init, feed
from test_xterra_residual_v130 import tone

class QRState(ct.Structure):
    _fields_=[(k,ct.c_double) for k in ('wc','ws','floor2','ref_limit2','signal_limit2','conditioning','c','s')]+[(k,ct.c_double*2) for k in ('origin','peak','energy')]+[('r',(ct.c_double*5)*3)]+[(k,ct.c_uint32) for k in ('block','count','last','have_last','bad')]


def oracle(fs,f,a,b):
    # Match the actual discrete oscillator rather than ideal continuous phase.
    w=math.tau*f/fs;wc,ws=math.cos(w),math.sin(w);c,s=1.,0.
    n=len(a);m=np.empty((n,3));m[:,0]=1
    for j in range(n):
        m[j,1:]=c,s;c,s=c*wc-s*ws,s*wc+c*ws
    y=np.column_stack((a,b)).astype(float);y=(y-y[0])/8388608
    coef=np.linalg.lstsq(m,y,rcond=None)[0];err=np.mean((y-m@coef)**2,axis=0)
    z=coef[1]+1j*coef[2];return z,err

class QRTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build_dir, load = cls.enterClassContext(native_workspace());p=Path(__file__).resolve().parent;out=cls.build_dir/'qr.so'
        subprocess.run([os.environ.get('XR_CC','gcc'),'-std=c99','-O2','-Wall','-Wextra','-Werror','-ffp-contract=off','-fno-math-errno','-shared','-fPIC',*(['-DXQ_WEIGHTED_ROTATIONS'] if os.environ.get('XQ_WEIGHTED_ROTATIONS')=='1' else []),str(p/'xterra_qr_stream.c'),str(p/'xterra_ref_stream.c'),'-lm','-o',str(out)],check=True)
        cls.lib=load(out);l=cls.lib
        l.xq_init.argtypes=[ct.POINTER(QRState),ct.c_uint32]+[ct.c_double]*5;l.xq_init.restype=ct.c_int
        l.xq_push.argtypes=[ct.POINTER(QRState),ct.c_uint32,ct.c_int,ct.c_int32,ct.c_int32,ct.POINTER(Result)];l.xq_push.restype=ct.c_int
        l.xq_reset.argtypes=[ct.POINTER(QRState)];l.xq_reset.restype=None

    def new(self,fs=48000,f=5000,n=400,floor=.01,rl=.1,sl=0):
        s=QRState();w=math.tau*f/fs;self.assertEqual(self.lib.xq_init(ct.byref(s),n,math.cos(w),math.sin(w),floor,rl,sl),0);return s
    def push(self,s,seq,x,y,ok=1):
        o=Result();rc=self.lib.xq_push(ct.byref(s),seq&0xffffffff,ok,x,y,ct.byref(o));return rc,o
    def feed(self,s,a,b,start=0):
        for j,(x,y) in enumerate(zip(a,b,strict=True)):rc,o=self.push(s,start+j,x,y)
        return rc,o
    def test_tight_grid(self):
        for fs,f,n in ((48000,5000,400),(96000,8000,800),(192000,15000,1600),(192000,15000,65536),(192000,95900,400),(192000,6,65536)):
            for amp,dc,phase in ((.1,.8,.3),(.3,-.2,.7),(.7,.1,0)):
                b=tone(fs,f,n,amp,dc,phase);a=tone(fs,f,n,.08,.7,.9);z,e=oracle(fs,f,a,b);rel=math.sqrt(e[1])/abs(z[1])
                for factor in (.5,2,10000):
                    with self.subTest(fs=fs,f=f,n=n,amp=amp,factor=factor):
                        rc,o=self.feed(self.new(fs,f,n,rl=rel*factor),a,b)
                        self.assertEqual((rc,o.reason),(2,4) if factor<1 else (1,0))
                        self.assertAlmostEqual(o.ref_residual_power/e[1],1,places=3)
                        if rc==1:self.assertLess(abs(complex(o.i,o.q)-z[0]/z[1]),1e-10)
    def test_noise_and_signal_gate(self):
        rng=random.Random(135);fs,f,n=48000,5000,400
        for noise in (1,20,1000,100000):
            for j in range(12):
                a=[x+rng.randint(-noise,noise) for x in tone(fs,f,n,.1,.2,rng.random()*6)]
                b=[x+rng.randint(-noise,noise) for x in tone(fs,f,n,.3,-.2,rng.random()*6)]
                z,e=oracle(fs,f,a,b)
                for factor in (.5,2):
                    with self.subTest(noise=noise,j=j,factor=factor):
                        rc,o=self.feed(self.new(sl=math.sqrt(e[0])/abs(z[1])*factor),a,b)
                        self.assertEqual((rc,o.reason),(2,5) if factor<1 else (1,0))
                        self.assertAlmostEqual(o.signal_residual_power/e[0],1,places=4)
                        if rc==1:self.assertLess(abs(complex(o.i,o.q)-z[0]/z[1]),1e-10)
        a=tone(fs,f,n,.1,.2,.7);b=tone(fs,f,n,.3);z,e=oracle(fs,f,a,b)
        rc,o=self.feed(self.new(sl=math.sqrt(e[0])/abs(z[1])),a,b);self.assertEqual((rc,o.reason),(2,6))
        rc,o=self.feed(self.new(sl=1e-100),[7654321]*n,b);self.assertEqual((rc,o.reason,o.i,o.q,o.signal_residual_power),(1,0,0,0,0))
    def test_lifecycle(self):
        s=self.new();a=tone(48000,5000,400,.3)
        self.assertEqual(self.push(s,10,100,100)[0],0);before=bytes(s)
        for seq in (10,9,10+0x80000000):
            self.assertEqual(self.push(s,seq,8388607,8388607)[0],3);self.assertEqual(bytes(s),before)
        self.assertEqual(self.push(s,12,a[0],a[0])[0],4)
        rc,o=self.feed(s,a[1:],a[1:],13);self.assertEqual((rc,o.reason,o.i,o.q),(1,0,1,0))
        for bad in (-2147483648,-8388608,8388607,2147483647):
            for chan in (0,1):
                self.lib.xq_reset(ct.byref(s));b=a.copy();b[10]=bad
                rc,o=self.feed(s,b if chan==0 else a,b if chan==1 else a,0xffffff80)
                self.assertEqual((rc,o.reason,o.i,o.q),(2,1,0,0))
                self.assertEqual(self.feed(s,a,a,0xffffff80+400)[0],1)
        self.lib.xq_reset(ct.byref(s));self.push(s,0,0,0,0)
        rc,o=self.feed(s,a[1:],a[1:],1);self.assertEqual((rc,o.reason),(2,1))
        self.assertEqual(self.feed(s,a,[0]*400,400)[1].reason,3)
        before=bytes(s);self.assertEqual(self.lib.xq_init(ct.byref(s),7,0,1,.1,.1,0),-1);self.assertEqual(bytes(s),before)
        self.assertEqual(self.lib.xq_init(ct.byref(s),400,0,1,.1,1e-200,0),-1);self.assertEqual(bytes(s),before)
        self.assertEqual(self.lib.xq_push(ct.byref(s),800,1,0,0,None),-1);self.assertEqual(bytes(s),before)
    def test_minimum_block_and_high_dc(self):
        for fs,f,n in ((48000,12000,8),(192000,6,65536),(192000,95900,1600)):
            a=tone(fs,f,n,.000001,.9,.1);b=tone(fs,f,n,.00001,.8,.7);z,e=oracle(fs,f,a,b)
            rc,o=self.feed(self.new(fs,f,n,floor=1e-7),a,b)
            self.assertEqual(rc,1);self.assertLess(abs(complex(o.i,o.q)-z[0]/z[1]),1e-10)
            self.assertAlmostEqual(o.ref_residual_power/e[1],1,places=5)
    def test_weighted_boundary_stress(self):
        # Difficult early pivots, not just clean sinusoids. Final design matrix
        # is well conditioned by the public configuration contract.
        rng=random.Random(136);fs=192000
        for n in (8,32,400,4096,65536):
            for f in (fs*2.00001/n,fs/2-fs/(2*n)):
                for noise in (1,50000):
                    a=tone(fs,f,n,.07,.65,.23);b=tone(fs,f,n,.13,-.6,1.7)
                    a=[x+rng.randint(-noise,noise) for x in a]
                    b=[x+rng.randint(-noise,noise) for x in b]
                    # First few frames get independent disturbances to stress
                    # the large transient coefficients of the unit-diagonal R.
                    a[0]+=10000;a[1]-=12000;b[1]+=15000;b[2]-=20000
                    z,e=oracle(fs,f,a,b);rel=math.sqrt(e[1])/abs(z[1])
                    for factor in (.95,1.05):
                        with self.subTest(n=n,f=f,noise=noise,factor=factor):
                            rc,o=self.feed(self.new(fs,f,n,rl=rel*factor),a,b)
                            self.assertEqual((rc,o.reason),(2,4) if factor<1 else (1,0))
                            self.assertLess(abs(o.ref_residual_power/e[1]-1),1e-6)
                            self.assertLess(abs(o.signal_residual_power/e[0]-1),1e-6)
                            if rc==1:self.assertLess(abs(complex(o.i,o.q)-z[0]/z[1]),1e-8)
