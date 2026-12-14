"""Held-soil filter-scale normalization, frozen decision and uncertainty audit."""
import argparse, hashlib, json, math
from pathlib import Path
import numpy as np
from scipy.stats import beta, binomtest
from mis_sample_benchmark import load, group, KERNELS, project, SOILS, DEPTHS, threshold
ROOT=Path(__file__).resolve().parent
FACTORS=(.8,1.,1.2,1.5)

def envelope(z,axis):
    x=project(z,axis); r=np.zeros((len(KERNELS),len(x)))
    for j,k in enumerate(KERNELS):
        if len(x)>=len(k):r[j,len(k)-1:]=abs(np.convolve(x,k,'valid'))
    return r

def fit_scale(peaks):
    a=np.asarray(peaks,dtype=float)
    if a.ndim!=2 or not len(a) or a.shape[1]!=len(KERNELS) or not np.isfinite(a).all():raise ValueError('invalid calibration peaks')
    s=np.median(a,axis=0)
    if np.any(s<=0):raise ValueError('zero scale')
    return s

def decision(r,scale,lim):
    ids=np.flatnonzero(np.max(r/np.asarray(scale)[:,None],axis=0)>lim)
    return int(ids[0]) if len(ids) else None

def bounds(k,n):
    if not 0<=k<=n or n<=0:raise ValueError('invalid count')
    return {'lower95_one_sided':float(beta.ppf(.05,k,n-k+1)) if k else 0.,'upper95_one_sided':float(beta.ppf(.95,k+1,n-k)) if k<n else 1.}

def add(d,key,hit):
    v=d.setdefault(key,[0,0]);v[0]+=int(hit);v[1]+=1

def run(path):
    frozen=json.loads((ROOT/'mis_sample_v092.json').read_text())
    with path.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=frozen['archive_sha256']:raise ValueError('archive mismatch')
    rows=load(path); pooled={}; folds={}; pairs={}; delays={}
    for held in SOILS:
        fold=frozen['folds'][held]; axis=fold['axis']; lim=fold['operating_points']['0.02']['limits']['projected']; fit=[];cal=[]
        for s in SOILS:
            if s==held:continue
            for d in DEPTHS:
                blanks=[z for soil,dep,t,z in rows if (soil,dep,t)==(s,d,'Empty')]
                fit.extend(blanks[::2]);cal.extend(blanks[1::2])
        assert len(fit)==fold['fit'] and len(cal)==fold['calibration']
        scale=fit_scale([envelope(z,axis).max(axis=1) for z in fit]); cp=[envelope(z,axis).max(axis=1) for z in cal]
        assert np.isclose(threshold([max(p) for p in cp],.02),lim,rtol=1e-12)
        nlim=threshold([max(p/scale) for p in cp],.02)
        counts={};folds[held]={'fit':len(fit),'cal':len(cal),'scale':scale.tolist(),'reference_limit':lim,'normalized_limit':nlim,'counts':counts}
        for s,d,t,z in rows:
            if s!=held:continue
            r=envelope(z,axis); ref=decision(r,[1]*3,lim)
            methods={f'frozen_x{m:g}':decision(r,[1]*3,lim*m) for m in FACTORS}
            methods['normalized']=decision(r,scale,nlim)
            label=group(t); tags=[label]+(['coins/'+d] if label=='coins' else [])
            for name,idx in methods.items():
                for tag in tags:
                    add(counts.setdefault(name,{}),tag,idx is not None);add(pooled.setdefault(name,{}),tag,idx is not None)
                    p=pairs.setdefault(name,{}).setdefault(tag,{'gained':0,'lost':0,'both':0,'neither':0});p['both' if idx is not None and ref is not None else 'gained' if idx is not None else 'lost' if ref is not None else 'neither']+=1
                if label=='coins' and idx is not None and ref is not None:delays.setdefault(name,[]).append(idx-ref)
    for g in ('coins','empty','other_metal','wood','rock'):assert pooled['frozen_x1'][g]==frozen['pooled']['0.02']['projected'][g]
    return {'archive_sha256':sha,'sweeps':len(rows),'folds':folds,'pooled':pooled,'paired':pairs,'paired_blank_p_nominal':{n:float(binomtest(p['gained'],p['gained']+p['lost'],.5).pvalue) if p['gained']+p['lost'] else 1. for n,d in pairs.items() for p in [d['empty']]},'blank_bounds_nominal_iid':{n:{s:bounds(*v['counts'][n]['empty']) for s,v in folds.items()}|{'pooled':bounds(*m['empty'])} for n,m in pooled.items()},'coin_delay_samples':{n:{'n':len(v),'median':float(np.median(v)),'max':int(max(v)),'later':sum(x>0 for x in v)} for n,v in delays.items()},'scope':'Reused MIS2019. Fit source-only scales, source-only joint calibration, held-soil evaluation. Fixed factors are sensitivity diagnostics, not a tuning rule. Binomial bounds and paired p-values descriptive under iid assumption only; repeated physical objects and shared folds preclude independent confirmation. No promotion.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=run(a.archive)
    with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:r[k] for k in ('pooled','blank_bounds_nominal_iid','coin_delay_samples','paired_blank_p_nominal')},indent=2))
