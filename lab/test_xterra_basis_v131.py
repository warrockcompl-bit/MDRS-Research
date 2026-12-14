"""Immutable basis cache must survive block, fault and configuration boundaries."""
import ctypes as ct
import math
import os
import unittest
from native_workspace import native_workspace
from test_xterra_ref_stream import build, init, feed, wave, Result


def basis(s):
    return (s.mc,s.ms,s.cc,s.ss,s.cs)


class CachedBasisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build_dir, load = cls.enterClassContext(native_workspace())
        cls.lib=build(cls.build_dir/'stream.so',os.environ.get('XR_CC','gcc'), load=load)


    def test_reset_gap_fault_and_stale(self):
        s=init(self.lib); old=basis(s);r=Result()
        a=wave(48000,5000,400)
        self.assertEqual(feed(self.lib,s,a,a)[0],1)
        self.assertEqual(basis(s),old)
        self.assertEqual(self.lib.xr_push(ct.byref(s),405,0,0,0,ct.byref(r)),4)
        self.assertEqual(self.lib.xr_push(ct.byref(s),405,1,0,0,ct.byref(r)),3)
        self.assertEqual(feed(self.lib,s,a[:399],a[:399],406)[0],2)
        self.assertEqual(basis(s),old)
        self.lib.xr_reset(ct.byref(s))
        self.assertEqual(basis(s),old)
        rc,r=feed(self.lib,s,a,a,900)
        self.assertEqual((rc,r.i,r.q),(1,1,0))

    def test_successful_reinit_replaces_cache(self):
        s=init(self.lib);old=basis(s)
        fs,f,n=96000,15000,800;w=math.tau*f/fs
        self.assertEqual(self.lib.xr_init(ct.byref(s),n,math.cos(w),math.sin(w),.05,.1,0),0)
        self.assertNotEqual(basis(s),old)
        fresh=init(self.lib,fs,f,n)
        self.assertEqual(basis(s),basis(fresh))
        a=wave(fs,f,n);b=wave(fs,f,n,i=.3,q=.2)
        rc,r=feed(self.lib,s,a,b);rc2,r2=feed(self.lib,fresh,a,b)
        self.assertEqual(rc,1);self.assertEqual(rc,rc2)
        self.assertEqual(tuple(getattr(r,k) for k,_ in Result._fields_),tuple(getattr(r2,k) for k,_ in Result._fields_))
