"""Exact adversarial missing-sample count for frozen FIR with reset on each gap."""
import argparse, ctypes as ct, hashlib, io, json, os, subprocess, zipfile
from pathlib import Path
import numpy as np
import h5py
from native_workspace import native_workspace
from mis_stream_replay import ROOT, NAME, P, build, state, replay

def load_lib(path, *, load=ct.CDLL):
    subprocess.run([os.environ.get('CC','cc'),'-std=c99','-O2','-fPIC','-shared','-Wall','-Wextra','-Werror','-ffp-contract=off','-DMIS_EMBEDDED',str(ROOT/'mis_multigap.c'),'-o',str(path)],check=True)
    lib=load(str(path));fn=lib.mis_minimum_drops
    fn.argtypes=[P,P,ct.c_size_t,ct.c_float,ct.c_float,ct.c_float,ct.POINTER(ct.c_int32),ct.c_size_t,ct.POINTER(ct.c_size_t)];fn.restype=ct.c_int
    return lib

def drops(lib,z,axis,limit):
    i=np.ascontiguousarray(z.real,dtype=np.float32);q=np.ascontiguousarray(z.imag,dtype=np.float32)
    points=np.empty(len(z),np.int32);used=ct.c_size_t()
    if lib.mis_minimum_drops(i.ctypes.data_as(P),q.ctypes.data_as(P),len(z),*axis,limit,points.ctypes.data_as(ct.POINTER(ct.c_int32)),len(z),ct.byref(used)):raise ValueError('invalid input')
    return points[:used.value].tolist()

def survives(base,z,axis,limit,points):
    # Never concatenate disjoint data. Each contiguous segment starts fresh.
    start=0
    for end in [*points,len(z)]:
        if replay(base,state(base,axis,limit),z[start:end])[1].any():return True
        start=end+1
    return False

def audit(archive,base,lib):
    frozen=json.loads((ROOT/'mis_sample_v092.json').read_text())
    with archive.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=frozen['archive_sha256']:raise ValueError('archive mismatch')
    hist={}; checks=0;samples=0;sweeps=0
    with zipfile.ZipFile(archive) as arc:
        for name in sorted(arc.namelist()):
            m=NAME.fullmatch(name)
            if not m:raise ValueError(name)
            soil,depth,target=m.groups();fold=frozen['folds'][soil];axis=fold['axis'];limit=fold['operating_points']['0.02']['limits']['projected']
            with h5py.File(io.BytesIO(arc.read(name))) as f:
                if f['data/block1_items'][0]!=b'4.77 kHz':raise ValueError('frequency')
                z=f['data/block1_values'][:,0]
            pts=drops(lib,z,axis,limit);n=len(pts);sweeps+=1;samples+=len(z)
            if bool(n)!=survives(base,z,axis,limit,[]):raise RuntimeError('baseline mismatch')
            if survives(base,z,axis,limit,pts):raise RuntimeError('witness failed')
            checks+=2
            for j in range(n):
                if not survives(base,z,axis,limit,pts[:j]+pts[j+1:]):raise RuntimeError('redundant witness point')
                checks+=1
            for label in (target,target+'/'+depth):
                h=hist.setdefault(label,{});h[str(n)]=h.get(str(n),0)+1
    return dict(sha256=sha,sweeps=sweeps,samples=samples,replay_checks=checks,histogram=hist,scope='Exact minimum number of individual deleted samples to erase all alarms with reset; overlapping windows, adversarial positions, not failure probabilities or localization; reused MIS2019.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    with native_workspace() as (d, load):
        r=audit(a.archive,build(d/'base.so',('-DMIS_EMBEDDED','-ffp-contract=off'), load=load),load_lib(d/'drops.so', load=load))
    with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps(r,indent=2))
