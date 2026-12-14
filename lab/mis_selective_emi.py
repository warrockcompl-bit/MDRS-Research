"""Causal gated harmonic subtraction; frozen MIS2019 thresholds, exploratory."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from mis_sample_benchmark import load, group, project, KERNELS
from mis_periodic_noise import disturbance, amplitude, trace, comb
PERIODS=(64,128)
HALF=128
GUARD=32
SCENARIOS=('nominal','tone64','tone128','two_tones','drift64to128','weak64','novel96','burst64')
MODES=('reference','comb_dual','gated_harmonic')
WARMUP=2*HALF+GUARD+max(map(len,KERNELS))-1

def cancel(r,limit):
    """Estimate on two disjoint past blocks; protect current and preceding samples."""
    r=np.asarray(r,dtype=float)
    if r.ndim!=1 or not np.isfinite(r).all() or not np.isfinite(limit) or limit<=0:raise ValueError('invalid inputs')
    n=len(r); out=r.copy(); active=np.zeros(n,dtype=bool)
    idx=np.arange(2*HALF+GUARD,n)
    if not len(idx):return out,active
    stop=idx-GUARD;mid=stop-HALF;start=mid-HALF
    t=np.arange(n)
    for period in PERIODS:
        osc=np.exp(-2j*np.pi*t/period);cs=np.r_[0j,np.cumsum(r*osc)]
        a=2*(cs[mid]-cs[start])/HALF;b=2*(cs[stop]-cs[mid])/HALF;mean=(a+b)/2
        ok=(np.minimum(abs(a),abs(b))>=.5*limit)&(abs(a-b)<=.35*abs(mean))
        out[idx]-=np.where(ok,(mean*osc[idx].conj()).real,0.);active[idx]|=ok
    return out,active

def gated_trace(x,limit):
    out=np.zeros(len(x));active=np.zeros(len(x),dtype=bool)
    for k in KERNELS:
        if len(x)<len(k):continue
        r=np.convolve(x,k,'valid');y,g=cancel(r,limit)
        np.maximum(out[len(k)-1:],abs(y),out=out[len(k)-1:]);active[len(k)-1:]|=g
    return out,active

def noise(n,sc,limit,phase):
    if sc=='novel96':return amplitude(96,limit)*np.sin(2*np.pi*np.arange(n)/96+phase)
    if sc=='burst64':
        x=disturbance(n,'tone64',limit,phase);t=np.arange(n);return x*((t>=n//3)&(t<2*n//3))
    return disturbance(n,sc,limit,phase)

def timing(a,clean,radius=32):
    """Temporal agreement proxy, not target localization."""
    ai=np.flatnonzero(a);ci=np.flatnonzero(clean)
    if not len(ai) or not len(ci):return None,False
    j=np.searchsorted(ci,ai);lo=ci[np.maximum(0,j-1)];hi=ci[np.minimum(len(ci)-1,j)]
    return int(ai[0]-ci[0]),bool(np.any(np.minimum(abs(ai-lo),abs(ai-hi))<=radius))

def comb_response():
    return [{'period_samples':p,'gain':float(abs(np.cos(np.pi*32/p)*np.cos(np.pi*64/p)))} for p in (32,48,64,80,96,128,192,256,512,1024)]

def run(archive):
    frozen=json.loads(Path(__file__).with_name('mis_sample_v092.json').read_text())
    with archive.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=frozen['archive_sha256']:raise ValueError('archive digest mismatch')
    rows=load(archive);pooled={};soils={};delay={};flags={};pairs={};steady={};startup={}
    phases=np.random.default_rng(108).uniform(0,2*np.pi,len(rows))
    for i,(soil,d,t,z) in enumerate(rows):
        fold=frozen['folds'][soil];limit=fold['operating_points']['0.02']['limits']['projected'];x=project(z,fold['axis']);clean=trace(x)>limit;g=group(t)
        for sc in SCENARIOS:
            y=x+noise(len(x),sc,limit,phases[i]);base=trace(y);adapt,active=gated_trace(y,limit)
            f=flags.setdefault(sc,{}).setdefault(g,[0,0,0,0]);f[0]+=int(active.any());f[1]+=1;f[2]+=int(active.sum());f[3]+=len(active)
            for m,r in zip(MODES,(base,trace(comb(y,PERIODS)),adapt)):
                a=r>limit;hit=bool(a.any());ref=bool((base>limit).any())
                for root in (pooled,soils.setdefault(soil,{})):
                    c=root.setdefault(sc,{}).setdefault(m,{}).setdefault(g,[0,0]);c[0]+=int(hit);c[1]+=1
                p=pairs.setdefault(sc,{}).setdefault(m,{}).setdefault(g,[0,0,0,0]);p[2*int(ref)+int(hit)]+=1
                if len(a)>WARMUP:
                    for root,region in ((steady,a[WARMUP:]),(startup,a[:WARMUP])):
                        c=root.setdefault(sc,{}).setdefault(m,{}).setdefault(g,[0,0]);c[0]+=int(region.any());c[1]+=1
                if g=='coins':
                    delta,near=timing(a,clean);v=delay.setdefault(sc,{}).setdefault(m,{'n':0,'near':0,'first':[]});v['n']+=1;v['near']+=int(near)
                    if delta is not None:v['first'].append(delta)
    for g in ('empty','coins','other_metal','wood','rock'):assert pooled['nominal']['reference'][g]==frozen['pooled']['0.02']['projected'][g]
    for sc in delay.values():
        for v in sc.values():
            a=np.array(v.pop('first'));v.update({'both':len(a),'median':float(np.median(a)) if len(a) else None,'p95':float(np.quantile(a,.95)) if len(a) else None,'worst_late':int(a.max()) if len(a) else None,'first_within32':int((abs(a)<=32).sum())})
    return {'archive_sha256':sha,'sweeps':len(rows),'seed':108,'periods':PERIODS,'half':HALF,'guard':GUARD,'min_amplitude':.5,'max_disagreement':.35,'decisions':len(rows)*len(SCENARIOS)*len(MODES),'pooled':pooled,'warmup_samples':WARMUP,'post_warmup':steady,'startup':startup,'soils':soils,'activation_order':['active_sweeps','sweeps','active_samples','samples'],'activation':flags,'paired_order':['neither','new','lost','both'],'paired':pairs,'coin_timing':delay,'dual_comb_response':comb_response(),'scope':'Repeated exploratory MIS2019, synthetic projected-axis EMI; frozen v0.92 thresholds; timing proxy only; no independent validation.'}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=run(a.archive)
    with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
