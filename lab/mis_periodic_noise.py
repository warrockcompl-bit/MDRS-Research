"""Frozen-threshold stress on measured MIS2019 with synthetic periodic baseband noise."""
import argparse, hashlib, json
from pathlib import Path
from functools import lru_cache
import numpy as np
from scipy.signal import iirnotch,lfilter,lfilter_zi
from mis_sample_benchmark import load,group,SOILS,KERNELS,project
from mis_efficient_bank import fir_bank,schedule
Q=5.
MODES={'reference':(), 'notch64':(64,), 'notch128':(128,), 'dual':(64,128),'comb64':(64,),'comb128':(128,),'comb_dual':(64,128)}
SCENARIOS=('nominal','tone64','tone128','mismatch72','drift64to128','two_tones','weak64','weak128')
@lru_cache(None)
def coefficients(p):
    b,a=iirnotch(2/p,Q);return b,a,lfilter_zi(b,a)
def notch(x,periods):
    """Causal filtering, constant initial input, no look-ahead."""
    y=np.asarray(x,dtype=float)
    for p in periods:
        b,a,zi=coefficients(p);y,_=lfilter(b,a,y,zi=zi*y[0])
    return y
@lru_cache(None)
def amplitude(period,limit):
    gain=max(abs(np.dot(k,np.exp(2j*np.pi*np.arange(len(k))/period))) for k in KERNELS)
    return 1.5*limit/gain
def comb(x,periods):
    """Causal half-period averaging; DC preserved, broad comb nulls."""
    y=np.asarray(x,dtype=float)
    for p in periods:
        d=p//2
        delayed=np.r_[np.full(min(d,len(y)),y[0]),y[:max(0,len(y)-d)]]
        y=(y+delayed)*.5
    return y
def disturbance(n,sc,limit,phase):
    t=np.arange(n,dtype=float)
    def tone(p,offset=0):return amplitude(p,limit)*np.sin(2*np.pi*t/p+phase+offset)
    if sc=='nominal':return np.zeros(n)
    if sc=='tone64':return tone(64)
    if sc=='tone128':return tone(128)
    if sc=='weak64':return tone(64)/3
    if sc=='weak128':return tone(128)/3
    if sc=='mismatch72':return tone(72)
    if sc=='two_tones':return (tone(64)+tone(128,np.pi/3))/np.sqrt(2)
    if sc=='drift64to128':return amplitude(64,limit)*np.sin(2*np.pi*(t/64+(1/128-1/64)*t*t/(2*max(n-1,1)))+phase)
    raise ValueError('unknown scenario')
def trace(x):return schedule(fir_bank(x),len(x),(1,1,1))
def run(archive):
    frozen=json.loads(Path(__file__).with_name('mis_sample_v092.json').read_text())
    with archive.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=frozen['archive_sha256']:raise ValueError('archive digest mismatch')
    rows=load(archive);pooled={};folds={};paired={};delay={};nominal_delay={}
    phases=np.random.default_rng(107).uniform(0,2*np.pi,len(rows))
    for held in SOILS:
        fold=frozen['folds'][held];axis=fold['axis'];limit=fold['operating_points']['0.02']['limits']['projected']
        for i,(soil,d,t,z) in enumerate(rows):
            if soil!=held:continue
            x=project(z,axis);g=group(t);clean=trace(x)>limit
            for sc in SCENARIOS:
                for rep in range(1 if sc=='nominal' else 2):
                    key=f'{sc}/{rep}';y=x+disturbance(len(x),sc,limit,phases[i]+rep*np.pi/2);ref=trace(y)>limit
                    for name,periods in MODES.items():
                        alarm=ref if name=='reference' else trace(comb(y,periods) if name.startswith('comb') else notch(y,periods))>limit
                        hit=bool(alarm.any());rh=bool(ref.any())
                        for root in (pooled,folds.setdefault(held,{})):
                            for label in ([g,'coins/'+d] if g=='coins' else [g]):
                                c=root.setdefault(key,{}).setdefault(name,{}).setdefault(label,[0,0]);c[0]+=hit;c[1]+=1
                        p=paired.setdefault(key,{}).setdefault(name,{}).setdefault(g,[0,0,0,0]);p[2*int(rh)+int(hit)]+=1
                        if g=='coins' and clean.any() and hit:nominal_delay.setdefault(key,{}).setdefault(name,[]).append(int(np.flatnonzero(alarm)[0]-np.flatnonzero(clean)[0]))
                        if g=='coins' and rh and hit:delay.setdefault(key,{}).setdefault(name,[]).append(int(np.flatnonzero(alarm)[0]-np.flatnonzero(ref)[0]))
    for g in ('empty','coins','other_metal','wood','rock'):assert pooled['nominal/0']['reference'][g]==frozen['pooled']['0.02']['projected'][g]
    return {'archive_sha256':sha,'sweeps':len(rows),'Q':Q,'seed':107,'scenarios':list(SCENARIOS),'modes':MODES,'decisions':len(rows)*len(MODES)*(1+2*(len(SCENARIOS)-1)),'pooled':pooled,'folds':folds,'paired_order':['neither','new','lost','both'],'paired':paired,'coin_delays':{k:{m:{'n':len(v),'median':float(np.median(v)),'p95':float(np.quantile(v,.95)),'max':max(v),'min':min(v)} for m,v in ms.items()} for k,ms in delay.items()},'coin_delay_vs_clean':{k:{m:{'n':len(v),'median':float(np.median(v)),'p95':float(np.quantile(v,.95)),'max':max(v),'min':min(v)} for m,v in ms.items()} for k,ms in nominal_delay.items()},'scope':'Measured MIS2019 single channel plus synthetic additive baseband tones; fixed axes and thresholds; no measured EMI; periods in samples; no independent validation.'}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=run(a.archive)
    with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
