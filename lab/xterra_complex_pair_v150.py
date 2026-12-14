"""Offline two-template hypothesis test on synthetic post-demodulation IQ."""
import json
import numpy as np
from scipy.signal import lfilter
from xterra_pair_resolution_v149 import T, TIME, PICK, N, coefficients, noise, pulses, resolved, threshold
WIDTHS=(.01,.025)

def complex_observe(z,h):
    z=np.asarray(z); h=np.asarray(h)
    if z.shape[-1]!=N or h.ndim!=1 or len(h)%2!=1 or not np.isfinite(z).all() or not np.isfinite(h).all(): raise ValueError('shape/support')
    d=(len(h)-1)//2
    if PICK[0]<d or PICK[-1]+d>=N: raise ValueError('support')
    return lfilter(h,[1.],z,axis=-1)[...,PICK+d]

class Bank:
    def __init__(self,h,widths=WIDTHS):
        widths=tuple(widths)
        if not widths or any(not np.isfinite(w) or w<=0 for w in widths): raise ValueError("widths")
        self.centers=TIME[1:-1]; self.blocks=[]
        for width in widths:
            a=complex_observe(np.exp(-.5*((T[None,:]-self.centers[:,None])/width)**2),h)
            a=a/np.linalg.norm(a,axis=1)[:,None]
            i,j=np.triu_indices(len(a),k=2)
            rho=np.sum(a[i]*a[j],axis=1); den=1-rho*rho
            if np.any(den<=1e-6): raise ValueError('ill-conditioned template pair')
            self.blocks.append((a,i,j,rho,den))
    def fit(self,y):
        y=np.asarray(y)
        if y.ndim!=2 or y.shape[1]!=len(TIME) or not np.isfinite(y).all(): raise ValueError('trace')
        single=np.full(len(y),-np.inf);pair=single.copy();loc=np.zeros((len(y),2))
        for a,i,j,rho,den in self.blocks:
            p=y@a.T; e=np.abs(p)**2
            single=np.maximum(single,e.max(axis=1))
            # Projection energy with complex amplitudes and real templates.
            val=(e[:,i]+e[:,j]-2*rho*np.real(p[:,i]*p[:,j].conj()))/den
            k=val.argmax(axis=1);best=val[np.arange(len(y)),k];take=best>pair
            pair[take]=best[take]
            loc[take]=self.centers[np.stack((i[k[take]],j[k[take]]),axis=1)]
        return pair,np.maximum(0,pair-single),loc

def matched(loc,centers):
    loc=np.asarray(loc); centers=np.asarray(centers)
    if loc.ndim!=2 or loc.shape[1]!=2 or not np.isfinite(loc).all() or centers.shape!=loc.shape or not np.isfinite(centers).all() or np.any(centers[:,1]<=centers[:,0]): raise ValueError('centers')
    tol=np.minimum(.0125,(centers[:,1]-centers[:,0])/3)
    return np.max(abs(loc-centers),axis=1)<=tol

def single_trials(rng,n,width,condition):
    center=.5+rng.uniform(-1/240,1/240,(n,1))
    amp=rng.uniform(.4,1.2,(n,1))*np.exp(1j*rng.uniform(0,2*np.pi,(n,1)))
    return amp*np.exp(-.5*((T-center)/width)**2)+noise(rng,n,condition)

def audit(n_cal=1500,n_blank=1500,n_single=1000,n_pair=128, *, widths=WIDTHS, eval_widths=(.01,.025,.017), seed=150, stress_widths=()):
    h,sha=coefficients(); h=h['fir49']; bank=Bank(h,widths)
    result={'scope':'synthetic post-demodulation IQ; offline template fit; no hardware','source_sha256':sha,'seed':seed,'bank_widths_ms':[w*1000 for w in widths],'alpha':.05,'counts':[n_cal,n_blank,n_single,n_pair],'conditions':{}}
    for ci,condition in enumerate(('white','interference')):
        rc,rb,rsc,rsh,rp=[np.random.default_rng(np.random.SeedSequence([seed,ci,k])) for k in range(5)]
        cal=complex_observe(noise(rc,n_cal,condition),h);blank=complex_observe(noise(rb,n_blank,condition),h)
        p,_,_=bank.fit(cal);level=threshold(p[:,None]);peak_level=threshold(abs(cal))
        split_level=max(threshold(bank.fit(complex_observe(single_trials(rsc,n_single,w,condition),h))[1][:,None]) for w in widths)
        def decide(y):
            p,d,l=bank.fit(y);return p>level,(p>level)&(d>split_level),l
        detected,split,_=decide(blank)
        out={'levels':{'pair_energy':level,'split_improvement':split_level,'peak':peak_level},'blank':{'model_alert':int(detected.sum()),'model_split':int(split.sum()),'peak_alert':int((abs(blank).max(axis=1)>peak_level).sum()),'peak_split':int(resolved(abs(blank),peak_level).sum())},'single':[],'pair':[]}
        for width in (*eval_widths,*stress_widths):
            y=complex_observe(single_trials(rsh,n_single,width,condition),h);_,split,_=decide(y)
            out['single'].append({'width_ms':width*1000,'model_split':int(split.sum()),'peak_split':int(resolved(abs(y),peak_level).sum())})
            if width in stress_widths: continue
            for ratio in (1.,.4):
                for phase in (0,90,180):
                    for ms in (15,25,35,45,60,80,100):
                        s,c=pulses(rp,n_pair,width,ms/1000,ratio,np.deg2rad(phase));y=complex_observe(s+noise(rp,n_pair,condition),h)
                        _,split,loc=decide(y);model=split&matched(loc,c);peak=resolved(abs(y),peak_level,c)
                        out['pair'].append({'width_ms':width*1000,'ratio':ratio,'phase_deg':phase,'spacing_ms':ms,'model':int(model.sum()),'peak':int(peak.sum()),'model_only':int((model&~peak).sum()),'peak_only':int((peak&~model).sum())})
        result['conditions'][condition]=out
    return result

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--expanded',action='store_true');args=parser.parse_args()
    result=audit(1000,1000,500,64,widths=tuple(np.linspace(.01,.025,7)),eval_widths=(.01,.025,.017,.019),seed=151,stress_widths=(.032,)) if args.expanded else audit()
    print(json.dumps(result,indent=2,allow_nan=False))
