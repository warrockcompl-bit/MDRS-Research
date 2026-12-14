"""Offline two-object overlap stress: no physical target positions or new hardware data."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from mis_sample_benchmark import load, KERNELS, SOILS
from mis_event_audit import COINS, OTHERS, SHIFTS, RATIOS, crop, padded, scaled, scores, events

ROOT = Path(__file__).resolve().parent
TOL = 16  # samples, fixed diagnostic tolerance, not physical distance
GAP = 16
LOOK = 16
DELAYS = tuple((len(k)-1)//2 for k in KERNELS)
MAX_DELAY = max(DELAYS)


def aligned(s):
    """Align FIR centers at fixed latency MAX_DELAY; never shift data earlier."""
    s = np.asarray(s, dtype=float)
    if s.ndim != 2 or s.shape[0] != len(DELAYS) or not np.isfinite(s).all():
        raise ValueError('invalid score bank')
    out = np.zeros(s.shape[1])
    for row, delay in zip(s, DELAYS):
        lag = MAX_DELAY-delay
        if lag == 0:
            np.maximum(out, row, out=out)
        elif lag < len(out):
            np.maximum(out[lag:], row[:-lag], out=out[lag:])
    return out


def event_peaks(v, limit):
    """One peak per merged threshold run; retrospective representative only."""
    return [lo+int(np.argmax(v[lo:hi+1])) for lo,hi in events(v,limit,GAP)]


def local_peaks(v, limit):
    """A local maximum confirmed LOOK samples later, no padded future.
    Earliest plateau index wins; no promise that a maximum is a target.
    """
    v = np.asarray(v, dtype=float)
    if v.ndim != 1 or not np.isfinite(v).all() or not np.isfinite(limit) or limit < 0:
        raise ValueError('invalid peak input')
    if len(v) < 2*LOOK+1:
        return []
    w = np.lib.stride_tricks.sliding_window_view(v, 2*LOOK+1)
    c = w[:,LOOK]
    ok = (c > limit) & (c > w[:,:LOOK].max(axis=1)) & (c >= w[:,LOOK+1:].max(axis=1))
    return (np.flatnonzero(ok)+LOOK).tolist()


def match(peaks, a, b):
    """Distinct peak indices within fixed tolerances of isolated anchors."""
    aa = [p for p in peaks if abs(p-a)<=TOL]
    bb = [p for p in peaks if abs(p-b)<=TOL]
    return bool(aa), any(p != q for p in aa for q in bb)


def update(root, key, peaks, a=None, b=None):
    r = root.setdefault(key, dict(n=0, any=0, multiple=0, coin_anchor=0, distinct=0))
    r['n']+=1; r['any']+=bool(peaks); r['multiple']+=len(peaks)>1
    if a is not None:
        ca, di = match(peaks,a,b); r['coin_anchor']+=ca; r['distinct']+=di


def evaluate(rows, frozen):
    single={}; mixed={}; pairs=[]; excluded=0
    methods={'merged':event_peaks,'local':local_peaks}
    for soil in SOILS:
        ref=frozen['folds'][soil]; axis=ref['axis']; limit=ref['operating_points']['0.02']['limits']['projected']
        crops={label:[] for label in (*COINS,*OTHERS)}
        for idx,(s,depth,label,z) in enumerate(rows):
            if s!=soil or label not in (*COINS,*OTHERS,'Empty'): continue
            v=aligned(scores(z,axis)); tag='coin' if label in COINS else 'other' if label in OTHERS else 'empty'
            for name,fn in methods.items(): update(single,f'{name}/{tag}',fn(v,limit))
            if label!='Empty':
                c=crop(z,axis)
                if c is None: excluded+=1
                else: crops[label].append((idx,c))
        for i,(ci,c) in enumerate(crops[COINS[0]]+crops[COINS[1]]):
            a=scaled(c,axis,limit,2.); sa=scores(padded(a),axis); va=aligned(sa); pa=int(np.argmax(va))
            for label in OTHERS:
                oi,o=crops[label][i%len(crops[label])]; pairs.append([soil,ci,oi])
                for r in RATIOS:
                    b=scaled(o,axis,limit,2.*r)
                    for d in SHIFTS:
                        # signed linear combination: recompute scores after mixing;
                        # cannot add magnitudes or combine the individual alarms.
                        pb=int(np.argmax(aligned(scores(padded(b,d),axis))))
                        for polarity in (1,-1):
                            v=aligned(scores(padded(a)+polarity*padded(b,d),axis))
                            for name,fn in methods.items():
                                update(mixed,f'{d}/{r}/{polarity}/{name}',fn(v,limit),pa,pb)
    return dict(single=single,mixed=mixed,pair_indices=pairs,excluded=excluded,
                shifts=SHIFTS,ratios=RATIOS,polarity=[1,-1],peak_tolerance=TOL,
                merge_gap=GAP,local_lookahead=LOOK,alignment_delay=MAX_DELAY,
                scope='Digital sum of tapered scaled isolated measured shapes; reused archive, no physical interaction or positions. Local maxima not target identity. Merged peak is retrospective; local peak available only after LOOK samples. No threshold or production changes.')


def run(archive):
    with archive.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    frozen=json.loads((ROOT/'mis_sample_v092.json').read_text())
    if sha!=frozen['archive_sha256']: raise ValueError('archive mismatch')
    return dict(archive_sha256=sha,**evaluate(load(archive),frozen))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('archive',type=Path); p.add_argument('--output',type=Path,required=True); a=p.parse_args()
    r=run(a.archive)
    with a.output.open('x') as f: json.dump(r,f,indent=2,allow_nan=False); f.write('\n')
    print(json.dumps(r['single'],indent=2))
