"""Continuous phase-error margins for frozen FIR, no threshold selection."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from mis_sample_benchmark import KERNELS, load, SOILS, group

ROOT=Path(__file__).resolve().parent
ANGLES=(0.,.1,.25,.5,1.,2.,5.)

def extrema(a,b,degrees):
    """Exact per-window extrema of |a*cos(t)+b*sin(t)| for |t|<=degrees.
    For a sweep, max of maxima is exact; max of minima is a lower bound
    on the minimum of the sweep envelope (one common witness sample).
    """
    a,b=np.broadcast_arrays(np.asarray(a,dtype=float),np.asarray(b,dtype=float))
    if not np.isfinite(a).all() or not np.isfinite(b).all() or not np.isfinite(degrees) or not 0<=degrees<=90:
        raise ValueError('invalid phase bound')
    t=np.deg2rad(degrees); x=np.abs(a); y=np.abs(b)
    r=np.hypot(x,y)
    high=np.where(np.arctan2(y,x)<=t,r,x*np.cos(t)+y*np.sin(t))
    low=np.maximum(0.,x*np.cos(t)-y*np.sin(t))
    return low,high

def run(archive):
    with archive.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    ref=json.loads((ROOT/'mis_sample_v092.json').read_text())
    if sha!=ref['archive_sha256']:raise ValueError('archive mismatch')
    rows=load(archive); counts={}; folds={}
    for soil,depth,label,z in rows:
        f=ref['folds'][soil]; u,v=f['axis']; lim=f['operating_points']['0.02']['limits']['projected']
        q=np.concatenate([np.convolve(z,k,'valid') for k in KERNELS]); a=q.real*u+q.imag*v; b=q.real*v-q.imag*u
        nominal=bool(np.max(np.abs(a))>lim); tag=group(label)
        for angle in ANGLES:
            lo,hi=extrema(a,b,angle); lower=float(lo.max()); upper=float(hi.max())
            status='guaranteed_alarm' if lower>lim else 'guaranteed_quiet' if upper<=lim else 'unresolved'
            # If angle zero lies inside the domain, guarantees cannot contradict it.
            if (status=='guaranteed_alarm' and not nominal) or (status=='guaranteed_quiet' and nominal):raise AssertionError('invalid bound')
            for table in (counts,folds.setdefault(soil,{})):
                for name in [tag]+(['coins/'+depth] if tag=='coins' else []):
                    c=table.setdefault(str(angle),{}).setdefault(name,dict(n=0,nominal_alarm=0,guaranteed_alarm=0,guaranteed_quiet=0,unresolved=0))
                    c['n']+=1;c['nominal_alarm']+=nominal;c[status]+=1
    for label in ('coins','empty','other_metal','wood','rock'):
        c=counts['0.0'][label]
        if [c['nominal_alarm'],c['n']]!=ref['pooled']['0.02']['projected'][label] or c['unresolved']:raise AssertionError('baseline mismatch')
    return dict(archive_sha256=sha,sweeps=len(rows),angles=ANGLES,counts=counts,folds=folds,scope='Constant common phase rotation of measured MIS2019 I/Q; exact quiet guarantee and sufficient fixed-witness alarm guarantee; unresolved does not imply missed detection. Reused data, no device phase tolerances or localization.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();r=run(a.archive)
    with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:{g:v[g] for g in ('coins','empty')} for k,v in r['counts'].items()},indent=2))
