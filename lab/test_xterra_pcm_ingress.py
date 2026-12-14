"""Post-receiver word representation and integration; no actual device I/O."""
import ctypes as ct
import math
import os
from pathlib import Path
import subprocess
import unittest
import test_xterra_ref_pipeline as prev
from native_workspace import native_workspace
from test_xterra_ref_stream import wave

class Ingress(ct.Structure):
    _fields_=[('pipeline',prev.Pipeline),('layout',ct.c_uint32),('target_slot',ct.c_uint32)]
class Result(ct.Structure):
    _fields_=[('block',prev.Output),('flags',ct.c_uint32)]

def encode(x,layout):
    u=x&0xffffff
    if layout==1:return u<<8
    if layout==2:return u
    return x&0xffffffff

def fields(o):
    r=o.ratio;d=o.detection
    return (r.i,r.q,r.ref_power,r.ref_residual_power,r.signal_residual_power,r.reason,
            d.score,d.alarm,d.flags,d.missing,o.dsp_status)

class IngressTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build_dir, load = cls.enterClassContext(native_workspace());root=Path(__file__).parent;dest=cls.build_dir/'ingress.so'
        cls.cc=os.environ.get('XR_CC','gcc');cls.root=root
        cls.sources=[str(root/x) for x in ('xterra_pcm_ingress.c','xterra_ref_stream.c','xterra_ref_pipeline.c','mis_stream.c','mis_input.c')]
        cls.flags=['-std=c99','-O2','-DMIS_EMBEDDED','-Wall','-Wextra','-Werror','-ffp-contract=off']
        subprocess.run([cls.cc,*cls.flags,'-shared','-fPIC',*cls.sources,'-o',str(dest)],check=True)
        cls.lib=load(dest);l=cls.lib
        l.xi_decode.argtypes=[ct.c_uint32,ct.c_uint32,ct.POINTER(ct.c_int32)];l.xi_decode.restype=ct.c_int
        l.xi_init.argtypes=[ct.POINTER(Ingress)]+[ct.c_uint32]*5+[ct.c_double]*5+[ct.c_uint32]+[ct.c_float]*3;l.xi_init.restype=ct.c_int
        l.xi_push.argtypes=[ct.POINTER(Ingress),ct.c_uint32,ct.c_int,ct.c_uint32,ct.c_uint32,ct.POINTER(Result)];l.xi_push.restype=ct.c_int
        l.xi_fault.argtypes=[ct.POINTER(Ingress)];l.xi_fault.restype=None
        l.xr_pipeline_init.argtypes=[ct.POINTER(prev.Pipeline)]+[ct.c_uint32]*3+[ct.c_double]*5+[ct.c_uint32]+[ct.c_float]*3;l.xr_pipeline_init.restype=ct.c_int
        l.xr_pipeline_push.argtypes=[ct.POINTER(prev.Pipeline),ct.c_uint32,ct.c_int,ct.c_int32,ct.c_int32,ct.POINTER(prev.Output)];l.xr_pipeline_push.restype=ct.c_int

    def args(self):
        w=math.tau*5000/48000
        return (48000,5000,400,math.cos(w),math.sin(w),.05,.1,0,120000,1,0,.02)
    def init(self,l=1,slot=0):
        s=Ingress();self.assertEqual(self.lib.xi_init(ct.byref(s),l,slot,*self.args()),0);return s
    def push(self,s,n,x,y,o,ok=1):
        a,b=(y,x) if s.target_slot else (x,y)
        return self.lib.xi_push(ct.byref(s),n&0xffffffff,ok,encode(a,s.layout),encode(b,s.layout),ct.byref(o))
    def test_exhaustive_all_signed_pcm24_values(self):
        # Exhaustive C loop avoids 50 million Python/FFI round trips.
        src=self.build_dir/'exhaustive.c';exe=src.with_suffix('')
        src.write_text('''#include "xterra_pcm_ingress.h"
int main(void){for(uint32_t u=0;u<16777216u;u++){
int32_t x=(int32_t)u-((u&0x800000u)?16777216:0),got=0;
if(xi_decode(1,u<<8,&got)||got!=x)return 1;
if(xi_decode(2,u,&got)||got!=x)return 2;
if(xi_decode(3,(uint32_t)x,&got)||got!=x)return 3;
}return 0;}''')
        subprocess.run([self.cc,*self.flags,'-I',str(self.root),str(src),*self.sources,'-o',str(exe)],check=True)
        subprocess.run([str(exe)],check=True)
    def test_padding_and_invalid_layout(self):
        out=ct.c_int32(123)
        for layout,word in [(1,1),(2,0xff000000),(3,0x00800000),(3,0xff000001),(0,0),(4,0)]:
            self.assertEqual(self.lib.xi_decode(layout,word,ct.byref(out)),-1);self.assertEqual(out.value,123)
        self.assertEqual(self.lib.xi_decode(1,0,None),-1)
    def test_exact_parity_all_layouts_and_channel_orders(self):
        # 220 blocks to cover all FIR lengths; independent per configuration.
        frames=[]
        for k in range(220):
            a=wave(48000,5001,400,k*400,i=.05+.2*math.exp(-((k-170)/15)**2),q=.04,dc=.1)
            b=wave(48000,5001,400,k*400,i=.3,q=0,dc=.05)
            frames.append(list(zip(a,b)))
        p=prev.Pipeline();self.assertEqual(self.lib.xr_pipeline_init(ct.byref(p),*self.args()),0);ref=prev.Output();expected=[]
        for k,block in enumerate(frames):
            for j,(x,y) in enumerate(block):rc=self.lib.xr_pipeline_push(ct.byref(p),k*400+j,1,x,y,ct.byref(ref))
            expected.append((rc,fields(ref)))
        self.assertTrue(any(row[1][7] for row in expected))
        for layout in (1,2,3):
            for slot in (0,1):
                s=self.init(layout,slot);o=Result()
                for k,block in enumerate(frames):
                    for j,(x,y) in enumerate(block):rc=self.push(s,k*400+j,x,y,o)
                    self.assertEqual(o.flags,4);self.assertEqual((rc,fields(o.block)),expected[k])
    def test_fault_is_immediate_and_taints_block(self):
        s=self.init();o=Result();a=wave(48000,5000,400)
        for k in range(50):
            for j,x in enumerate(a):self.push(s,k*400+j,x,x,o)
        self.assertEqual(o.block.dsp_status,3)
        self.assertEqual(self.push(s,20000,0,0,o,0),0)
        self.assertEqual(o.flags,3);self.assertEqual(s.pipeline.detector.dsp.count,0)
        self.assertEqual(o.block.detection.alarm,0);self.assertEqual(o.block.dsp_status,0)
        for j,x in enumerate(a[1:],1):rc=self.push(s,20000+j,x,x,o)
        self.assertEqual((rc,o.flags,o.block.ratio.reason),(2,6,1))
        for j,x in enumerate(a):rc=self.push(s,20400+j,x,x,o)
        self.assertEqual((rc,o.flags,o.block.dsp_status),(1,4,2))
    def test_stale_and_restart(self):
        s=self.init();o=Result();self.push(s,10,3,4,o);before=bytes(s)
        self.assertEqual(self.push(s,10,8388607,0,o),3);self.assertEqual(bytes(s),before);self.assertEqual(o.flags,0)
        self.assertEqual(self.push(s,12,3,4,o),4);self.assertEqual(s.pipeline.demod.count,1)
        self.lib.xi_fault(ct.byref(s));self.assertEqual(s.pipeline.demod.count,0);self.assertEqual(self.push(s,0,3,4,o),0)
    def test_malformed_padding_and_rail(self):
        s=self.init();o=Result()
        self.assertEqual(self.lib.xi_push(ct.byref(s),0,1,1,0,ct.byref(o)),0);self.assertEqual(o.flags,3)
        self.lib.xi_fault(ct.byref(s));self.assertEqual(self.push(s,0,-8388608,0,o),0);self.assertEqual(o.flags,3)
    def test_pair_padding_matches_single_decoder(self):
        # Sweep every padding byte, both signs and both physical slots.
        for layout in (1,2,3):
            for slot in (0,1):
                s=self.init(layout,slot);o=Result()
                for x in (-8388607,-1,0,8388606):
                    for pad in range(256):
                        w=encode(x,layout)
                        w=(w&0xffffff00)|pad if layout==1 else (w&0xffffff)|(pad<<24)
                        sample=ct.c_int32(0)
                        valid=self.lib.xi_decode(layout,w,ct.byref(sample))==0
                        for corrupt_slot in (0,1):
                            self.lib.xi_fault(ct.byref(s))
                            words=[encode(17,layout),encode(17,layout)];words[corrupt_slot]=w
                            rc=self.lib.xi_push(ct.byref(s),0,1,*words,ct.byref(o))
                            self.assertEqual((rc,o.flags,s.pipeline.demod.bad),(0,0 if valid else 3,0 if valid else 1))
                            if valid:
                                expected=(x,17) if corrupt_slot==slot else (17,x)
                                self.assertEqual((s.pipeline.demod.target.origin,s.pipeline.demod.ref.origin),expected)
    def test_pair_fault_priority_and_recovery_all_layouts(self):
        for layout in (1,2,3):
            for slot in (0,1):
                s=self.init(layout,slot);o=Result()
                a=wave(48000,5000,400)
                for bad in (-8388608,8388607):
                    for channel in (0,1):
                        self.lib.xi_fault(ct.byref(s))
                        self.assertEqual(self.push(s,0,10,20,o),0);before=bytes(s)
                        words=[10,20];words[channel]=bad
                        self.assertEqual(self.push(s,0,*words,o),3)
                        self.assertEqual((o.flags,bytes(s)),(0,before))
                        self.assertEqual(self.push(s,1,*words,o),0);self.assertEqual(o.flags,3)
                        for j in range(2,400):rc=self.push(s,j,a[j],a[j],o)
                        self.assertEqual((rc,o.flags,o.block.ratio.reason),(2,6,1))
                        for j,x in enumerate(a):rc=self.push(s,400+j,x,x,o)
                        self.assertEqual((rc,o.flags,o.block.dsp_status),(1,4,2))
    def test_failure_does_not_mutate_state(self):
        s=self.init();o=Result();self.push(s,0,1,2,o);before=bytes(s)
        for l,slot in [(0,0),(1,2)]:
            self.assertEqual(self.lib.xi_init(ct.byref(s),l,slot,*self.args()),-1);self.assertEqual(bytes(s),before)
        self.assertEqual(self.lib.xi_push(None,0,1,0,0,ct.byref(o)),-1);self.assertEqual(o.flags,0);self.assertEqual(o.block.detection.alarm,0)
if __name__=='__main__':unittest.main()
