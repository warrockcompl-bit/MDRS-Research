"""Experimental replay of published, already offline-filtered RX phase features.
Not a causal detector qualification. No device I/O or parameter promotion.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import numpy as np

DT = .02
TAU = 2.
GATE_SIGMA = 5.
SIGMA_FLOOR = 1e-6
REF = '907ac32dc9f1a54ebd4ebbeb8007841bf90f1b5a'
ROOT = f'https://raw.githubusercontent.com/neuroandriyanov/FerroDsp/{REF}/docs/measurements/2026-11-10_11/data/'
STAGES = {
    'rx_copper_parallel_01': ('96e3fcff76dc91e65fde4077a3453df8d0007c6d', 21.297153),
    'rx_copper_perpendicular_01': ('e6aeedb3dfe374c0d2416609ae5e26b9cb5ca767', 50.072099),
    'rx_aluminum_parallel_01': ('fe623925f7860e123c089075c41db269f78ea628', 22.781869),
    'rx_aluminum_perpendicular_01': ('6cf62798e6dc9761fd9d692c8f9f6cd4898a1cad', 23.497439),
    'rx_ring_parallel_01': ('d829a97e171c61a5bf096bf46bfa82c5774289c4', 22.596885),
    'rx_ring_perpendicular_01': ('9ddd63f7c880248f22f9119b68a6e0a0ec57b19b', 23.048945),
    'rx_steel_plate_parallel_01': ('290cdc20f6d8a898b7858d91f1080e6eab94998e', 23.772858),
    'rx_steel_plate_perpendicular_01': ('2b708905ab1e36563716d336e670a83b87ae19fa', 24.996176),
}


def audit(data, cue):
    t, x, fit_mask, active = (np.asarray(data[k]) for k in ('t','phase_deg','base','active'))
    if (t.ndim != 1 or len(t)<2 or x.shape!=t.shape or t.dtype.kind!='f' or x.dtype.kind!='f'
            or any(m.shape!=t.shape or m.dtype!=np.bool_ for m in (fit_mask,active))):
        raise ValueError('expected float vectors and bool masks')
    if not np.isfinite(cue) or not np.isfinite(t).all() or np.any(np.diff(t)<=0):
        raise ValueError('invalid time grid')
    if np.any(fit_mask & ((t>=cue-2)|active)) or np.any(active & (t<cue)):
        raise ValueError('overlapping or nonhistorical masks')
    fit=x[fit_mask & np.isfinite(x)]
    if len(fit)<2: raise ValueError('insufficient baseline')
    base=float(np.median(fit)); sigma=max(SIGMA_FLOOR,1.4826*float(np.median(np.abs(fit-base))))
    gate=GATE_SIGMA*sigma; alpha=1-np.exp(-DT/TAU)
    state=np.full(3,base); error=np.full((len(t),3),np.nan); last=None; interrupted=False; gaps=0
    for i in range(len(t)):
        if t[i]<cue-2: continue
        if not np.isfinite(x[i]):
            interrupted=True
            continue
        # Count each interruption between accepted observations once,
        # including runs of invalid samples with intact timestamps.
        gap=last is None or interrupted or t[i]-last>1.8*DT
        if gap and last is not None: gaps+=1
        last=t[i]; interrupted=False
        e=x[i]-state
        error[i]=e  # output before state update, no future inputs
        if not gap:
            state[1]+=alpha*e[1]
            if abs(e[2])<=gate: state[2]+=alpha*e[2]
    ok=np.isfinite(error).all(axis=1)
    pre=ok & (t<cue); act=ok & active & (t>=cue)
    if not pre.any() or not act.any(): raise ValueError('missing evaluation window')
    peak=np.flatnonzero(act)[np.argmax(np.abs(error[act,0]))]
    if error[peak,0]==0: raise ValueError('undefined retention on zero peak')
    results=[]
    for k in range(3):
        e=error[:,k]
        results.append(dict(pre_n=int(pre.sum()),pre_rms=float(np.sqrt(np.mean(e[pre]**2))),
          pre_over_gate=int(np.sum(np.abs(e[pre])>gate)),at_fixed_peak=float(e[peak]),
          retention=float(e[peak]/error[peak,0]),active_peak=float(np.max(np.abs(e[act]))),
          active_over_gate=int(np.sum(np.abs(e[act])>gate))))
    return dict(n=len(t),fit=len(fit),active=int(act.sum()),base=base,sigma=sigma,gate=gate,
                peak_time=float(t[peak]),gaps=gaps,results=results)


def load_pinned(path, stage):
    expected,cue=STAGES[stage]; raw=Path(path).read_bytes()
    sha=hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
    if sha!=expected: raise ValueError('unexpected Git blob')
    # Analyze the exact immutable snapshot used for the Git blob hash.
    with np.load(io.BytesIO(raw),allow_pickle=False) as data:
        result=audit(data,cue)
    return dict(stage=stage,sha=sha,bytes=len(raw),**result)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=STAGES); p.add_argument('npz',type=Path)
    a=p.parse_args(); print(json.dumps(load_pinned(a.npz,a.stage),indent=2,allow_nan=False))
