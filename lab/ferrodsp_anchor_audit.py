"""Bounded background adaptation on already filtered external RX features.

Experimental only: the calibration anchor cannot distinguish a target from ground drift.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import numpy as np
from ferrodsp_target_audit import audit as original_audit, STAGES, DT, TAU


def bounded_residual(t, x, *, base, sigma, start, cap_sigma=1.):
    """Residual before update; no update on the first frame following a gap.

    Limit baseline displacement to cap_sigma*sigma from the calibration anchor.
    The triangle inequality bounds the residual change relative to fixed baseline.
    """
    t, x = np.asarray(t), np.asarray(x)
    if (t.ndim != 1 or x.shape != t.shape or len(t)<2 or t.dtype.kind!='f'
            or x.dtype.kind!='f' or not np.isfinite(t).all() or np.any(np.diff(t)<=0)):
        raise ValueError('invalid time or feature vector')
    if not all(np.isfinite(v) for v in (base,sigma,start,cap_sigma)) or sigma<=0 or cap_sigma<0:
        raise ValueError('invalid calibration or cap')
    cap=cap_sigma*sigma; gate=5*sigma
    lo,hi=base-cap,base+cap
    if not all(np.isfinite(v) for v in (cap,gate,lo,hi)):
        raise ValueError('unrepresentable bounds')
    alpha=-np.expm1(-DT/TAU)
    out=np.full(len(t),np.nan); displacement=np.full(len(t),np.nan)
    state=base; last=None
    for i in range(len(t)):
        if t[i]<start: continue
        if not np.isfinite(x[i]):
            last=None; continue
        gap=last is None or t[i]-last>1.8*DT
        last=t[i]
        e=x[i]-state
        if not np.isfinite(e): raise ValueError('unrepresentable residual')
        out[i]=e; displacement[i]=state-base
        if not gap and abs(e)<=gate:
            state=min(hi,max(lo,state+alpha*e))
    return out, displacement


def audit(data, cue, cap_sigma=1.):
    # Preserve v138 fit, baseline, masks, and comparator semantics exactly.
    prior=original_audit(data,cue)
    t,x=np.asarray(data['t']),np.asarray(data['phase_deg'])
    e,d=bounded_residual(t,x,base=prior['base'],sigma=prior['sigma'],start=cue-2,cap_sigma=cap_sigma)
    fixed=x-prior['base']; gate=prior['gate']; cap=cap_sigma*prior['sigma']
    ok=np.isfinite(e); pre=ok&(t<cue); act=ok&data['active']&(t>=cue)
    peak=np.flatnonzero(act)[np.argmax(np.abs(fixed[act]))]
    protected=act&(np.abs(fixed)>gate+cap)
    return dict(**prior, cap_sigma=cap_sigma, cap=cap,
        protected_count=int(protected.sum()), violations=int(np.sum(protected&(np.abs(e)<=gate))),
        max_baseline_displacement=float(np.nanmax(np.abs(d))),
        bounded=dict(pre_rms=float(np.sqrt(np.mean(e[pre]**2))),
            pre_over_gate=int(np.sum(np.abs(e[pre])>gate)),retention=float(e[peak]/fixed[peak]),
            active_over_gate=int(np.sum(np.abs(e[act])>gate))))


def load_pinned(path, stage):
    expected,cue=STAGES[stage]; raw=Path(path).read_bytes()
    sha=hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
    if sha!=expected: raise ValueError('unexpected Git blob')
    # Analyze the exact immutable snapshot used for the Git blob hash.
    with np.load(io.BytesIO(raw),allow_pickle=False) as data:
        result=audit(data,cue)
    return dict(stage=stage,sha=sha,bytes=len(raw),**result)


def drift_stress():
    """Synthetic blank drift, no target. Report threshold occupancy, not false events."""
    t=np.arange(2000)*DT; rows=[]
    for slope in (0.,.1,.5,1.): # sigma per second
        x=slope*t
        d=dict(t=t,phase_deg=x,base=t<8,active=t>=10)
        # Known ideal calibration instead of deriving noise scale from drift.
        e,_=bounded_residual(t,x,base=0.,sigma=1.,start=0.)
        a=-np.expm1(-DT/TAU); state=0.; free=[]
        for i,v in enumerate(x):
            r=v-state; free.append(r)
            if i: state+=a*r
        keep=t>=10
        rows.append(dict(slope_sigma_per_s=slope, n=int(keep.sum()),
             fixed_over=int(np.sum(abs(x[keep])>5)),ema_over=int(np.sum(abs(np.array(free)[keep])>5)),
             bounded_over=int(np.sum(abs(e[keep])>5))))
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=STAGES); p.add_argument('npz',type=Path)
    a=p.parse_args(); print(json.dumps(load_pinned(a.npz,a.stage),indent=2,allow_nan=False))
