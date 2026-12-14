"""Replay frozen v0.92 settings on all MIS2019 sweeps; compile C99 host library.
No new fitting or tuning; added categories are descriptive only.
"""
import argparse
import ctypes as ct
import hashlib
import io
import json
import os
import re
import subprocess
import zipfile
from pathlib import Path
import h5py
import numpy as np
from native_workspace import native_workspace
from mis_sample_benchmark import KERNELS, LABEL, group

ROOT=Path(__file__).resolve().parent
NAME=re.compile(r'\d+_(Coop|Rocky|UnCoop)_(Flush|5cm|10cm)_([A-Za-z0-9]+)\.h5')
P=ct.POINTER(ct.c_float)
class State(ct.Structure):
    _fields_=[('ring',ct.c_float*193),('axis_i',ct.c_float),('axis_q',ct.c_float),('threshold',ct.c_float),('next',ct.c_uint32),('count',ct.c_uint32)]

def build(path, extra_flags=(), *, load=ct.CDLL):
    subprocess.run([os.environ.get('CC','cc'),'-std=c99','-O2','-fPIC','-shared','-Wall','-Wextra','-Werror','-pedantic',*extra_flags,str(ROOT/'mis_stream.c'),'-lm','-o',str(path)],check=True)
    lib=load(str(path));lib.mis_init.argtypes=[ct.POINTER(State),ct.c_float,ct.c_float,ct.c_float];lib.mis_init.restype=ct.c_int
    lib.mis_reset.argtypes=[ct.POINTER(State)];lib.mis_reset.restype=None
    lib.mis_push.argtypes=[ct.POINTER(State),ct.c_float,ct.c_float,P,ct.POINTER(ct.c_int)];lib.mis_push.restype=ct.c_int
    lib.mis_block.argtypes=[ct.POINTER(State),P,P,ct.c_size_t,P,ct.POINTER(ct.c_uint8)];lib.mis_block.restype=ct.c_int
    return lib

def state(lib,axis,limit):
    s=State()
    if lib.mis_init(ct.byref(s),*axis,limit): raise ValueError('invalid configuration')
    return s

def replay(lib,s,z):
    i=np.ascontiguousarray(z.real,dtype=np.float32);q=np.ascontiguousarray(z.imag,dtype=np.float32)
    scores=np.empty(len(z),np.float32);alarms=np.empty(len(z),np.uint8)
    if lib.mis_block(ct.byref(s),i.ctypes.data_as(P),q.ctypes.data_as(P),len(z),scores.ctypes.data_as(P),alarms.ctypes.data_as(ct.POINTER(ct.c_uint8))): raise ValueError('invalid sample')
    return scores,alarms

def reference(z,axis):
    q=z.real*axis[0]+z.imag*axis[1];scores=np.zeros(len(z))
    for k in KERNELS:
        if len(q)>=len(k):
            np.maximum(scores[len(k)-1:],np.abs(np.convolve(q,k,'valid')),out=scores[len(k)-1:])
    return scores

def run(archive,lib):
    frozen=json.loads((ROOT/'mis_sample_v092.json').read_text())
    with archive.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=frozen['archive_sha256']: raise ValueError('archive differs from v0.92')
    metrics={};by_soil={};old={};max_error=0.;max_peak_error=0.;mismatch=0;sample_mismatch=0;total=0;n=0;minimum_margin=float('inf')
    with zipfile.ZipFile(archive) as arc:
        for name in sorted(arc.namelist()):
            m=NAME.fullmatch(name)
            if not m: raise ValueError('unexpected member: '+name)
            soil,depth,target=m.groups();fold=frozen['folds'][soil];axis=fold['axis'];limit=fold['operating_points']['0.02']['limits']['projected']
            with h5py.File(io.BytesIO(arc.read(name))) as f:
                g=f['data']; assert g['block1_items'][0]==b'4.77 kHz'
                z=g['block1_values'][:,0]
            if len(z)<193 or not np.isfinite(z).all(): raise ValueError(name)
            c,alarms=replay(lib,state(lib,axis,limit),z);r=reference(z,axis)
            hit=bool(alarms.any());expected=bool((r>limit).any());n+=1;total+=len(z)
            max_error=max(max_error,float(np.max(np.abs(c-r))));max_peak_error=max(max_peak_error,abs(float(c.max())-float(r.max())))
            mismatch+=hit!=expected;sample_mismatch+=int(np.count_nonzero(alarms!=(r>limit)))
            minimum_margin=min(minimum_margin,abs(float(r.max())-limit))
            for counter,key in [(metrics,target),(by_soil,soil+'/'+target)]+([(old,group(target))] if LABEL.fullmatch(name) else []):
                v=counter.setdefault(key,[0,0]);v[0]+=hit;v[1]+=1
    expected_old={k:v for k,v in frozen['pooled']['0.02']['projected'].items() if k in old}
    return dict(archive_sha256=sha,sweeps=n,samples=total,host_state_bytes=ct.sizeof(State),coefficients=171,coefficient_bytes=684,fir_mac_per_full_sample=171,projection_multiplications=2,peak_decision_mismatches=mismatch,sample_decision_mismatches=sample_mismatch,max_absolute_sample_error=max_error,max_absolute_peak_error=max_peak_error,min_peak_threshold_margin=minimum_margin,old_groups=old,v092_group_counts_match=old==expected_old,by_label=metrics,by_soil_label=by_soil,compiler=os.environ.get('CC','cc'))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    with native_workspace() as (d, load):r=run(a.archive,build(d/'mis.so', load=load))
    with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:v for k,v in r.items() if k not in ('by_soil_label',)},indent=2))
if __name__=='__main__':main()
