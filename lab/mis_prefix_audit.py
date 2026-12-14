"""Causal partial-template bank audit. Experimental, not a vendor DSP."""
import argparse, hashlib, json, math
from pathlib import Path
import numpy as np
from mis_sample_benchmark import KERNELS, load, project, group, SOILS, DEPTHS, threshold

# Predefined template fractions, not selected using evaluation labels.
FRACTIONS=(.5,.75)
ROOT=Path(__file__).resolve().parent

def prefix_kernel(k,fraction):
    """Chronological leading part of expected template, with affine nuisance removed.
    Reverse for convolution (newest sample first). Unit energy for comparability.
    """
    n=math.ceil(len(k)*fraction)
    if not 0<fraction<=1 or n<3: raise ValueError('invalid template length')
    v=np.asarray(k[:n],dtype=float).copy(); t=np.arange(n,dtype=float); t-=t.mean()
    v-=v.mean();v-=t*(v@t)/(t@t)
    norm=np.linalg.norm(v)
    if norm<=1e-15:raise ValueError('degenerate template')
    return v[::-1]/norm

def envelope(x,kernels):
    out=np.zeros(len(x))
    for k in kernels:
        if len(x)>=len(k):
            np.maximum(out[len(k)-1:],np.abs(np.convolve(x,k,'valid')),out=out[len(k)-1:])
    return out

def hit(r,lim):
    ids=np.flatnonzero(r>lim)
    return int(ids[0]) if len(ids) else None

def summarize(v):
    return {'n':len(v),'median':float(np.median(v)),'p05':float(np.quantile(v,.05)),'p95':float(np.quantile(v,.95)),'min':int(min(v)),'max':int(max(v))} if v else {'n':0}

def run(archive):
    with archive.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    frozen=json.loads((ROOT/'mis_sample_v092.json').read_text())
    if sha!=frozen['archive_sha256']:raise ValueError('archive mismatch')
    rows=load(archive); banks={'full':KERNELS,**{str(f):tuple(prefix_kernel(k,f) for k in KERNELS) for f in FRACTIONS}}
    pooled={}; details={}; delays={}; pairs={}
    for held in SOILS:
        axis=frozen['folds'][held]['axis']; limit=frozen['folds'][held]['operating_points']['0.02']['limits']['projected']
        # Match v0.92 split: whole sweeps, source soils only, alternating empty sweeps.
        cal=[]
        for s in SOILS:
            if s==held:continue
            for d in DEPTHS:cal.extend([z for soil,dep,t,z in rows if (soil,dep,t)==(s,d,'Empty')][1::2])
        scales={name:threshold([float(envelope(project(z,axis),bank).max()) for z in cal],.02) for name,bank in banks.items()}
        if not np.isclose(scales['full'],limit,rtol=1e-12,atol=0):raise ValueError('reference threshold mismatch')
        scales['full']=limit
        # Separate branch union, normalize by training-only thresholds, calibrate union on source blanks.
        union_scales={branch:threshold([max(float(envelope(project(z,axis),banks[n]).max())/scales[n] for n in ('full',branch)) for z in cal],.02) for branch in ('0.5','0.75')}
        counts={};details[held]={'calibration':len(cal),'thresholds':scales,'union_scales':union_scales,'counts':counts}
        for s,d,t,z in rows:
            if s!=held:continue
            x=project(z,axis); r={n:envelope(x,k) for n,k in banks.items()}
            a={n:hit(v,scales[n]) for n,v in r.items()}
            for branch, scale in union_scales.items():
                a['union_'+branch]=hit(np.maximum(r['full']/scales['full'],r[branch]/scales[branch]),scale)
            label=group(t);tags=[label]+(['coins/'+d] if label=='coins' else [])
            for n,idx in a.items():
                for tag in tags:
                    for target in (pooled,counts):
                        v=target.setdefault(n,{}).setdefault(tag,[0,0]);v[0]+=idx is not None;v[1]+=1
                if n=='full':continue
                for tag in tags:
                    p=pairs.setdefault(n,{}).setdefault(tag,{'gained':0,'lost':0,'both':0,'neither':0})
                    p['both' if idx is not None and a['full'] is not None else 'gained' if idx is not None else 'lost' if a['full'] is not None else 'neither']+=1
                    if idx is not None and a['full'] is not None:
                        delays.setdefault(n,{}).setdefault(tag,[]).append(idx-a['full'])
    for label in ('coins','empty','other_metal','wood','rock'):
        assert pooled['full'][label]==frozen['pooled']['0.02']['projected'][label]
    return {'archive_sha256':sha,'sweeps':len(rows),'bank_widths':{n:[len(k) for k in v] for n,v in banks.items()},'folds':details,'pooled':pooled,'paired':pairs,'first_alarm_delta_samples':{n:{t:{**summarize(v),'earlier':sum(x<0 for x in v),'later':sum(x>0 for x in v),'equal':sum(x==0 for x in v)} for t,v in d.items()} for n,d in delays.items()},'union_075_posthoc':True,'scope':'Exploratory reused MIS2019; held-soil source-only calibration; no known target coordinates; nominal 120 Hz only; full sweep alarm not localization; prefix variants are not independent validation or promoted DSP.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=run(a.archive)
    with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({'pooled':r['pooled'],'coin_delays':{n:d['coins'] for n,d in r['first_alarm_delta_samples'].items()}},indent=2))
