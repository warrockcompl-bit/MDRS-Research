"""Frozen FIR event fragmentation and digitally superposed measured-shape stress test.
Not a physical multi-target dataset: no distance, coupling or device claims.
"""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from mis_sample_benchmark import load, KERNELS, SOILS, project

GAPS=(0,16,48)
SHIFTS=(0,32,64,128,256)
RATIOS=(1,3,10)
COINS=('10Cent','1Euro')
OTHERS=('BallBearing','RingPull')
HALF=192

def scores(z,axis):
    z=np.asarray(z)
    if z.ndim!=1 or not np.isfinite(z).all() or len(z)<49: raise ValueError('invalid sweep')
    q=project(z,axis)
    v=np.zeros((len(KERNELS),len(z)))
    for j,k in enumerate(KERNELS):
        if len(z)>=len(k): v[j,len(k)-1:]=np.abs(np.convolve(q,k,'valid'))
    return v

def events(values,limit,gap):
    """Merge threshold runs separated by <=gap below-threshold samples.
    Start is causal; closing requires gap+1 quiet samples. No alarm suppression.
    """
    if gap<0 or not np.isfinite(limit) or limit<0: raise ValueError('invalid event parameters')
    t=np.flatnonzero(np.asarray(values)>limit)
    if not len(t):return []
    runs=np.split(t,np.flatnonzero(np.diff(t)>gap+1)+1)
    return [(int(r[0]),int(r[-1])) for r in runs]

def crop(z,axis):
    # Oracle selection only for construction of synthetic inputs, not live detection.
    s=scores(z,axis); b,t=np.unravel_index(np.argmax(s),s.shape)
    center=t-(len(KERNELS[b])-1)//2
    if center<HALF or center+HALF>=len(z): return None
    x=np.array(z[center-HALF:center+HALF+1],dtype=complex)
    x-=np.linspace(x[0],x[-1],len(x))
    x*=np.hanning(len(x))
    return x

def padded(x,shift=0):
    y=np.zeros(1024,dtype=complex)
    y[192+shift:192+shift+len(x)]=x
    return y

def scaled(x,axis,limit,amplitude):
    m=scores(padded(x),axis).max()
    if m<=0:raise ValueError('zero crop')
    return x*(limit*amplitude/m)

def peak(v):return int(np.argmax(v))

def separate(v,limit,gap,a,b):
    # Two distinct grouped alarm runs must contain the two isolated-control peaks.
    # Exact synthetic sample anchors; not physical target coordinates.
    e=events(v,limit,gap)
    aa={i for i,(lo,hi) in enumerate(e) if lo<=a<=hi}
    bb={i for i,(lo,hi) in enumerate(e) if lo<=b<=hi}
    return any(i!=j for i in aa for j in bb)

def evaluate(rows,frozen):
    single={str(g):{k:dict(n=0,alarm=0,multiple=0,total_events=0) for k in ('coin','other','empty')} for g in GAPS}
    mixed={f'{d}/{r}/{g}':dict(n=0,both_isolated=0,distinct=0,any_alarm=0,coin_anchor_alarm=0) for d in SHIFTS for r in RATIOS for g in GAPS}
    excluded=0; pairs=0; used=[]
    for soil in SOILS:
        ref=frozen['folds'][soil];axis=ref['axis'];limit=ref['operating_points']['0.02']['limits']['projected']
        crops={l:[] for l in (*COINS,*OTHERS)}
        for idx,(s,depth,label,z) in enumerate(rows):
            if s!=soil or label not in (*COINS,*OTHERS,'Empty'): continue
            v=scores(z,axis).max(axis=0); k='coin' if label in COINS else 'empty' if label=='Empty' else 'other'
            for g in GAPS:
                e=events(v,limit,g);m=single[str(g)][k];m['n']+=1;m['alarm']+=bool(e);m['multiple']+=len(e)>1;m['total_events']+=len(e)
            if label!='Empty':
                c=crop(z,axis)
                if c is None:excluded+=1
                else:crops[label].append((idx,c))
        coins=crops[COINS[0]]+crops[COINS[1]]
        for i,(ci,c) in enumerate(coins):
            a=scaled(c,axis,limit,2.0);va=scores(padded(a),axis).max(axis=0);pa=peak(va)
            for label in OTHERS:
                if not crops[label]:raise ValueError('missing controls')
                oi,o=crops[label][i%len(crops[label])];pairs+=1;used.append([soil,ci,oi])
                for r in RATIOS:
                    b=scaled(o,axis,limit,2.0*r)
                    for d in SHIFTS:
                        vb=scores(padded(b,d),axis).max(axis=0);pb=peak(vb)
                        v=scores(padded(a)+padded(b,d),axis).max(axis=0)
                        for g in GAPS:
                            m=mixed[f'{d}/{r}/{g}'];m['n']+=1;m['both_isolated']+=bool(va[pa]>limit and vb[pb]>limit)
                            m['distinct']+=separate(v,limit,g,pa,pb);m['any_alarm']+=bool(v.max()>limit);m['coin_anchor_alarm']+=bool(v[pa]>limit)
    return dict(single=single,synthetic_mixture=mixed,pairs=pairs,excluded_crops=excluded,pair_indices=used)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    f=json.loads(Path(__file__).with_name('mis_sample_v092.json').read_text())
    with a.archive.open('rb') as h: sha=hashlib.file_digest(h,'sha256').hexdigest()
    if sha!=f['archive_sha256']:raise ValueError('archive hash mismatch')
    out=dict(archive_sha256=sha,gaps=GAPS,shifts=SHIFTS,ratios=RATIOS,**evaluate(load(a.archive),f))
    with a.output.open('x') as h:json.dump(out,h,indent=2,allow_nan=False);h.write('\n')
if __name__=='__main__':main()
