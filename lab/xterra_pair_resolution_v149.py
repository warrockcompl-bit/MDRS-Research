"""Synthetic complex-envelope comparison of deployed FIR coefficients (not ADC/device).
All variants share realizations, centered output grid, and blank false alarm target.
No coefficient or threshold selection from target outcomes.
"""
import hashlib
import json
import math
from pathlib import Path
import re
import numpy as np
from scipy.signal import lfilter

FS=480
N=480
T=np.arange(N)/FS
# Output centers in [0.25,0.75), matching uninterrupted xd_push phase.
PICK=np.arange(123,360,4)
TIME=T[PICK]
SOURCE=Path(__file__).with_name('xterra_iq_decimator.c')


def coefficients():
    raw=SOURCE.read_bytes()
    arrays=re.findall(rb'static const double h\[XD_DELAY\+1u\]=\{([^}]+)\}',raw)
    if len(arrays)!=2: raise ValueError('expected exactly two FIR tables')
    out={'bypass':np.ones(1)}
    for name,half,size in zip(('fir41','fir49'),arrays,(21,25)):
        h=np.array([float(x) for x in half.split(b',')]);
        if len(h)!=size or not np.isfinite(h).all() or abs(2*h[:-1].sum()+h[-1]-1)>1e-12:
            raise ValueError('invalid coefficient table')
        out[name]=np.r_[h,h[-2::-1]]
    return out,hashlib.sha256(raw).hexdigest()


def observe(z,h):
    """Full causal support; compare at equal physical center times, not availability."""
    z=np.asarray(z);h=np.asarray(h)
    if z.shape[-1]!=N or len(h)%2!=1 or not np.isfinite(z).all(): raise ValueError('shape/support')
    d=(len(h)-1)//2
    if PICK[0]<d or PICK[-1]+d>=N: raise ValueError('insufficient support')
    return np.abs(lfilter(h,[1.],z,axis=-1)[...,PICK+d])


def threshold(blank,alpha=.05):
    """Order statistic for trial-level blank false alarm, no target tuning."""
    x=np.asarray(blank)
    if x.ndim!=2 or not np.isfinite(x).all() or not 0<alpha<1: raise ValueError('blank/alpha')
    k=math.ceil((len(x)+1)*(1-alpha))
    if k>len(x): raise ValueError('insufficient calibration trials')
    return float(np.sort(x.max(axis=1))[k-1])


def resolved(y,level,centers=None):
    """Exactly two above-threshold local maxima, 20% valley, >=2 output steps.
    When centers supplied, both must match distinct true centers within tolerance.
    """
    y=np.asarray(y)
    if y.ndim!=2 or y.shape[1]!=len(TIME) or not np.isfinite(y).all() or not np.isfinite(level) or level<0: raise ValueError('trace/level')
    if centers is not None:
        centers=np.asarray(centers)
        if centers.shape!=(len(y),2) or not np.isfinite(centers).all() or np.any(centers[:,1]<=centers[:,0]): raise ValueError('centers')
    peaks=(y[:,1:-1]>y[:,:-2])&(y[:,1:-1]>y[:,2:])&(y[:,1:-1]>level)
    result=np.zeros(len(y),dtype=bool)
    for i in np.flatnonzero(peaks.sum(axis=1)==2):
        a,b=np.flatnonzero(peaks[i])+1
        if b-a<2 or y[i,a+1:b].min()>.8*min(y[i,a],y[i,b]): continue
        if centers is not None:
            tol=min(.0125,(centers[i,1]-centers[i,0])/3)
            if max(abs(TIME[[a,b]]-centers[i]))>tol: continue
        result[i]=True
    return result


def noise(rng,n,condition):
    z=(rng.normal(size=(n,N))+1j*rng.normal(size=(n,N)))/np.sqrt(2)
    if condition=='white': return .18*z
    if condition!='interference': raise ValueError('condition')
    z*=.28
    for f,amp in ((115,.5),(235,.5),(7,.06)):
        z+=amp*np.exp(1j*(2*np.pi*f*T+rng.uniform(0,2*np.pi,(n,1))))
    return z


def pulses(rng,n,sigma,spacing,ratio,phase):
    middle=.5+rng.uniform(-1/240,1/240,(n,1))
    centers=middle+np.array([-.5,.5])*spacing
    a=np.exp(-.5*((T-centers[:,0,None])/sigma)**2)
    b=np.exp(-.5*((T-centers[:,1,None])/sigma)**2)
    return a+ratio*np.exp(1j*phase)*b,centers


def audit(n_cal=2000,n_blank=2000,n_pair=256):
    filters,sha=coefficients(); result={'scope':'synthetic post-demodulation complex I/Q; not ADC or device','source_sha256':sha,'alpha':.05,'counts':{'calibration_per_condition':n_cal,'blank_per_condition':n_blank,'pair_per_case':n_pair},'conditions':{}}
    for ci,condition in enumerate(('white','interference')):
        # Explicitly independent RNG streams; paired across variants only.
        rc,rb,rs,rp=[np.random.default_rng(np.random.SeedSequence([149,ci,k])) for k in range(4)]
        cal=noise(rc,n_cal,condition);blank=noise(rb,n_blank,condition)
        levels={k:threshold(observe(cal,h)) for k,h in filters.items()}
        out={'blank':{},'single':[],'pair':[]}
        for k,h in filters.items():
            y=observe(blank,h)
            out['blank'][k]={'level':levels[k],'false_alarm_count':int(np.sum(y.max(axis=1)>levels[k])),'false_split_count':int(resolved(y,levels[k]).sum())}
        for sigma in (.01,.025):
            s,_=pulses(rs,n_pair,sigma,0,0,0);z=s+noise(rs,n_pair,condition)
            out['single'].append({'sigma_ms':sigma*1000,'false_split_counts':{k:int(resolved(observe(z,h),levels[k]).sum()) for k,h in filters.items()}})
            for ratio in (1.,.4):
                for phase in (0,90,180):
                    for ms in (15,25,35,45,60,80,100):
                        s,centers=pulses(rp,n_pair,sigma,ms/1000,ratio,np.deg2rad(phase));z=s+noise(rp,n_pair,condition)
                        decisions={k:resolved(observe(z,h),levels[k],centers) for k,h in filters.items()}
                        a,b=decisions['fir49'],decisions['fir41']
                        out['pair'].append({'sigma_ms':sigma*1000,'ratio':ratio,'phase_deg':phase,'spacing_ms':ms,'resolved_counts':{k:int(v.sum()) for k,v in decisions.items()},'paired_41_only':int((b&~a).sum()),'paired_49_only':int((a&~b).sum())})
        result['conditions'][condition]=out
    return result

if __name__=='__main__': print(json.dumps(audit(),indent=2,allow_nan=False))
