"""Offline phase-diversity guard, not a target count estimator or firmware."""
import json
import numpy as np
from xterra_pair_resolution_v149 import T, TIME, coefficients, noise, pulses, resolved, threshold
from xterra_complex_pair_v150 import Bank, complex_observe, matched, single_trials
WIDTHS=tuple(np.linspace(.01,.025,7))

def phase_rank_energy(y):
    y=np.asarray(y)
    if y.ndim!=2 or y.shape[1]!=len(TIME) or not np.isfinite(y).all():
        raise ValueError('trace')
    # Direct SVD avoids cancellation of the smaller Gram eigenvalue.
    return np.linalg.svd(np.stack((y.real,y.imag),axis=-1),compute_uv=False)[:,1]**2

def stress_single(rng,n,kind,condition):
    t=T-(.5+rng.uniform(-1/240,1/240,(n,1)))
    amp=rng.uniform(.4,1.2,(n,1))*np.exp(1j*rng.uniform(0,2*np.pi,(n,1)))
    if kind=='wide32': env=np.exp(-.5*(t/.032)**2)
    elif kind=='asymmetric': env=np.exp(-.5*(t/np.where(t<0,.012,.035))**2)
    elif kind=='two_lobes': env=np.exp(-.5*((t-.018)/.012)**2)+.6*np.exp(-.5*((t+.018)/.012)**2)
    elif kind=='rotating': env=np.exp(-.5*(t/.025)**2)*np.exp(1j*np.pi/2*np.tanh(t/.025))
    else: raise ValueError('shape')
    return amp*env+noise(rng,n,condition)

def audit(n_cal=1000,n_blank=1000,n_single=500,n_pair=64,seed=152):
    hs,sha=coefficients();h=hs['fir49'];bank=Bank(h,WIDTHS)
    out={'scope':'synthetic post-demodulation IQ; offline; no physical target-count evidence','source_sha256':sha,'seed':seed,'alpha':.05,'counts':[n_cal,n_blank,n_single,n_pair],'conditions':{}}
    for ci,condition in enumerate(('white','interference')):
        rc,rb,rsc,rsh,rp,rstress=[np.random.default_rng(np.random.SeedSequence([seed,ci,k])) for k in range(6)]
        cal=complex_observe(noise(rc,n_cal,condition),h); blank=complex_observe(noise(rb,n_blank,condition),h)
        pe=threshold(bank.fit(cal)[0][:,None]); pl=threshold(abs(cal))
        single_cal=[complex_observe(single_trials(rsc,n_single,w,condition),h) for w in WIDTHS]
        sl=max(threshold(bank.fit(y)[1][:,None]) for y in single_cal)
        rl=max(threshold(phase_rank_energy(y)[:,None]) for y in single_cal)
        def decide(y):
            p,d,l=bank.fit(y);split=(p>pe)&(d>sl);rank=phase_rank_energy(y)>rl
            return p>pe,split,split&rank,l
        def single(y):
            _,a,b,_=decide(y)
            return {'model':int(a.sum()),'guarded':int(b.sum()),'peak':int(resolved(abs(y),pl).sum())}
        alert,_,_,_=decide(blank)
        result={'levels':{'pair_energy':pe,'split_improvement':sl,'phase_rank':rl,'peak':pl},'blank':dict(single(blank),model_alert=int(alert.sum()),peak_alert=int((abs(blank).max(axis=1)>pl).sum())),'single':{},'pair':[]}
        for w in (.01,.017,.025):result['single'][str(w)]=single(complex_observe(single_trials(rsh,n_single,w,condition),h))
        for kind in ('wide32','asymmetric','two_lobes','rotating'):result['single'][kind]=single(complex_observe(stress_single(rstress,n_single,kind,condition),h))
        for w in (.01,.017,.025):
            for ratio in (1.,.4):
                for phase in (0,45,90,180):
                    for ms in (15,25,35,45,60,80,100):
                        s,c=pulses(rp,n_pair,w,ms/1000,ratio,np.deg2rad(phase));y=complex_observe(s+noise(rp,n_pair,condition),h)
                        _,a,b,l=decide(y); m=matched(l,c); peak=resolved(abs(y),pl,c)
                        result['pair'].append({'width_ms':w*1000,'ratio':ratio,'phase_deg':phase,'spacing_ms':ms,'model':int((a&m).sum()),'guarded':int((b&m).sum()),'peak':int(peak.sum())})
        out['conditions'][condition]=result
    return out

if __name__=='__main__': print(json.dumps(audit(),indent=2,allow_nan=False))
