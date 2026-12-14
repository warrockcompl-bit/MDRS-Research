"""Exact all-position single-gap sensitivity on frozen C FIR, not a physical fault probability."""
import argparse, ctypes as ct, hashlib, io, json, os, subprocess, zipfile
from pathlib import Path
import numpy as np
import h5py
from native_workspace import native_workspace
from mis_stream_replay import ROOT, NAME, P, build, state, replay


def loss_interval(n,length,first,last_start):
    """Inclusive gap starts removing every complete alarming window, or None."""
    if not 1<=length<=n: raise ValueError('invalid gap length')
    if first<0: return None
    lo=max(0,last_start-length+1); hi=min(first,n-length)
    return (lo,hi) if lo<=hi else None


def bounds_lib(path, *, load=ct.CDLL):
    subprocess.run([os.environ.get('CC','cc'),'-std=c99','-O2','-fPIC','-shared','-Wall','-Wextra','-Werror','-ffp-contract=off','-DMIS_EMBEDDED',str(ROOT/'mis_gap_geometry.c'),'-o',str(path)],check=True)
    lib=load(str(path)); lib.mis_alarm_window_bounds.argtypes=[P,P,ct.c_size_t,ct.c_float,ct.c_float,ct.c_float,ct.POINTER(ct.c_int32),ct.POINTER(ct.c_int32)];lib.mis_alarm_window_bounds.restype=ct.c_int
    return lib


def bounds(lib,z,axis,limit):
    i=np.ascontiguousarray(z.real,dtype=np.float32);q=np.ascontiguousarray(z.imag,dtype=np.float32)
    a=ct.c_int32();b=ct.c_int32()
    if lib.mis_alarm_window_bounds(i.ctypes.data_as(P),q.ctypes.data_as(P),len(z),*axis,limit,ct.byref(a),ct.byref(b)): raise ValueError('invalid samples')
    return a.value,b.value


def audit(archive,base,lib):
    frozen=json.loads((ROOT/'mis_sample_v092.json').read_text())
    with archive.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=frozen['archive_sha256']: raise ValueError('archive hash mismatch')
    groups={};crosschecks=0;sweeps=0;samples=0;scenarios=0
    lengths=(1,16,48)
    with zipfile.ZipFile(archive) as arc:
        for name in sorted(arc.namelist()):
            m=NAME.fullmatch(name)
            if not m:raise ValueError(name)
            soil,depth,target=m.groups();fold=frozen['folds'][soil];axis=fold['axis'];limit=fold['operating_points']['0.02']['limits']['projected']
            with h5py.File(io.BytesIO(arc.read(name))) as f:
                if f['data/block1_items'][0]!=b'4.77 kHz':raise ValueError('frequency')
                z=f['data/block1_values'][:,0]
            n=len(z);sweeps+=1;samples+=n
            _,alarm=replay(base,state(base,axis,limit),z)
            first,last=bounds(lib,z,axis,limit)
            if first!=(int(np.flatnonzero(alarm)[0]) if alarm.any() else -1):raise RuntimeError('baseline mismatch')
            for length in lengths:
                interval=loss_interval(n,length,first,last);lost=0 if interval is None else interval[1]-interval[0]+1
                count=n-length+1;scenarios+=count
                # Replay boundaries and central case as independent check of formula;
                # reset suffix exactly as existing mis_input does after a forward gap.
                positions={0,count-1,count//2}
                if interval:positions.update(x for x in (interval[0]-1,interval[0],interval[1],interval[1]+1) if 0<=x<count)
                for g in positions:
                    _,post=replay(base,state(base,axis,limit),z[g+length:])
                    observed=bool(alarm[:g].any() or post.any());expected=first>=0 and not(interval and interval[0]<=g<=interval[1])
                    if observed!=expected:raise RuntimeError('gap formula mismatch')
                    crosschecks+=1
                key=str(length); group=groups.setdefault(key,{}).setdefault(target,dict(sweeps=0,baseline_alarm_sweeps=0,vulnerable_sweeps=0,positions=0,positions_on_alarm_sweeps=0,loss_positions=0))
                group['sweeps']+=1;group['baseline_alarm_sweeps']+=first>=0;group['vulnerable_sweeps']+=lost>0;group['positions']+=count;group['positions_on_alarm_sweeps']+=count if first>=0 else 0;group['loss_positions']+=lost
    return dict(scope='single contiguous deletion and reset; all positions on existing MIS2019, not independent trials, no physical fault rate, no sample timing or target localization',sha256=sha,sweeps=sweeps,samples=samples,enumerated_positions=scenarios,direct_suffix_crosschecks=crosschecks,by_gap_length_and_target=groups)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    with native_workspace() as (d, load):
        r=audit(a.archive,build(d/'base.so',('-DMIS_EMBEDDED','-ffp-contract=off'), load=load),bounds_lib(d/'bounds.so', load=load))
    with a.output.open('x',encoding='utf-8') as f:json.dump(r,f,indent=2);f.write('\n')
    print(json.dumps({k:v for k,v in r.items() if k!='by_gap_length_and_target'},indent=2))
