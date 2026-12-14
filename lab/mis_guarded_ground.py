"""Exploratory causal ground-axis tracking using disjoint past I/Q differences."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from mis_sample_benchmark import load, group, KERNELS, SOILS, DEPTHS
from mis_coin_benchmark import threshold
HISTORY=256
LAG=20
MAX_SLOPE=float(np.tan(np.deg2rad(10)))
MODES=('frozen','guarded_frozen_limit','guarded_calibrated','frozen_raised_limit','consensus_frozen_limit')

def slopes(z, axis, width):
    """Fit quiet vs dominant channel using samples strictly before FIR start."""
    z=np.asarray(z); a=np.asarray(axis)
    if z.ndim!=1 or not np.isfinite(z).all() or a.shape!=(2,) or not np.isclose(a@a,1) or width<1:
        raise ValueError('invalid input')
    quiet=z.real*a[0]+z.imag*a[1]; strong=-z.real*a[1]+z.imag*a[0]
    q=quiet[LAG:]-quiet[:-LAG]; s=strong[LAG:]-strong[:-LAG]
    # At t, FIR uses [t-width+1,t]. Latest difference ends at t-width.
    stop=np.maximum(0,np.arange(len(z))-width-LAG+1); start=np.maximum(0,stop-HISTORY)
    cross=np.r_[0.,np.cumsum(q*s)]; power=np.r_[0.,np.cumsum(s*s)]
    num=cross[stop]-cross[start]; den=power[stop]-power[start]
    b=np.divide(num,den,out=np.zeros_like(num),where=(den>1e-20)&(stop-start==HISTORY))
    return np.clip(b,-MAX_SLOPE,MAX_SLOPE)

def trace(z,axis):
    z=np.asarray(z); a=np.asarray(axis)
    q=z.real*a[0]+z.imag*a[1]; s=-z.real*a[1]+z.imag*a[0]
    base=np.zeros(len(z)); adapted=np.zeros(len(z))
    for k in KERNELS:
        w=len(k)
        if len(z)<w:continue
        rq=np.convolve(q,k,'valid'); rs=np.convolve(s,k,'valid'); b=slopes(z,a,w)[w-1:]
        np.maximum(base[w-1:],abs(rq),out=base[w-1:])
        np.maximum(adapted[w-1:],abs((rq-b*rs)/np.sqrt(1+b*b)),out=adapted[w-1:])
    return base,adapted

def add(d,k,hit):
    c=d.setdefault(k,[0,0]);c[0]+=int(hit);c[1]+=1

def paired_add(d,k,baseline,candidate):
    c=d.setdefault(k,{"lost":0,"new":0,"both":0,"neither":0}); c["lost" if baseline and not candidate else "new" if candidate and not baseline else "both" if baseline else "neither"]+=1

def run(archive):
    frozen=json.loads(Path(__file__).with_name('mis_sample_v092.json').read_text())
    with archive.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=frozen['archive_sha256']:raise ValueError('archive digest mismatch')
    rows=load(archive); out={}; pooled={}; paired={}; delays={}
    scenarios={'nominal':lambda z:z,'constant_rotation_1deg':lambda z:z*np.exp(1j*np.deg2rad(1)),
               'linear_rotation_0_to_3deg':lambda z:z*np.exp(1j*np.deg2rad(np.linspace(0,3,len(z)))),
               'gain_120pct':lambda z:z*1.2}
    for held in SOILS:
        fold=frozen['folds'][held]; axis=fold['axis']; limit=fold['operating_points']['0.02']['limits']['projected']
        cal=[]
        for soil in SOILS:
            if soil==held:continue
            for dep in DEPTHS:
                cal.extend([z for s,d,t,z in rows if s==soil and d==dep and t=='Empty'][1::2])
        assert len(cal)==fold['calibration']
        new_limit=threshold([trace(z,axis)[1].max() for z in cal],.02)
        result={}
        for name,transform in scenarios.items():
            modes={m:{} for m in MODES}; total=pooled.setdefault(name,{m:{} for m in MODES})
            for s,d,t,z in rows:
                if s!=held:continue
                b,a=trace(transform(z),axis); g=group(t)
                decision=(b.max()>limit,a.max()>limit,a.max()>new_limit,b.max()>new_limit,np.minimum(b,a).max()>limit)
                if g=='coins' and decision[0] and decision[-1]:
                    delays.setdefault(name,[]).append(int(np.flatnonzero(np.minimum(b,a)>limit)[0]-np.flatnonzero(b>limit)[0]))
                for m,hit in zip(MODES,decision):
                    paired_add(paired.setdefault(name,{}).setdefault(m,{}),g,decision[0],hit)
                    for key in ([g,'coins/'+d] if g=='coins' else [g]):
                        add(modes[m],key,hit);add(total[m],key,hit)
            result[name]=modes
        out[held]={'frozen_limit':limit,'candidate_limit':new_limit,'calibration_sweeps':len(cal),'scenarios':result}
    for g in ('empty','coins','other_metal','wood','rock'):
        assert pooled['nominal']['frozen'][g]==frozen['pooled']['0.02']['projected'][g]
    return {'archive_sha256':sha,'sweeps':len(rows),'history':HISTORY,'lag':LAG,'max_slope':MAX_SLOPE,'folds':out,'pooled':pooled,'paired_vs_frozen':paired,'consensus_coin_delay_samples':{k:{'count':len(v),'median':float(np.median(v)),'p95':float(np.quantile(v,.95)),'max':max(v),'delayed':sum(x>0 for x in v)} for k,v in delays.items()},'scope':'exploratory; held-soil validation on previously used MIS2019; synthetic rotation/gain perturbations; no C99 change'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=run(a.archive)
    with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps(r['pooled'],indent=2))
if __name__=='__main__':main()
