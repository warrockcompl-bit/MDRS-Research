"""Synthetic causal refresh study: not an estimate of detector drift or availability."""
import argparse
import json
from pathlib import Path
import numpy as np
from iq_calibration_guard import Limits, Session
from iq_affine_calibration import fit


def run(seed=127, trials=40):
    rng=np.random.default_rng(seed)
    r=np.tile(np.exp(1j*np.arange(16)*2*np.pi/16),4)
    h=.5*np.exp(1j*(np.arange(24)+.37)*2*np.pi/24)
    target=.2*np.exp(1j*np.arange(8)*2*np.pi/8)
    periods=(1,5,10,30)
    hz=4; steps=60*hz+1
    result={}
    for rate in (.05,.5,2.):
        rows={p:dict(errors=[],accepted=0,attempts=0,available=0,total=0) for p in periods}
        static=[]
        for _ in range(trials):
            initial=rng.uniform(-10,10); gain=rng.uniform(.85,1.15,2); offset=rng.uniform(-.02,.02,2)
            direction=rng.choice([-1,1]); walk=np.cumsum(rng.normal(0,.03/np.sqrt(hz),steps))
            def acquire(x,t):
                a=np.deg2rad(initial+direction*rate*t/hz+walk[t]); m=np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])@np.diag(gain)
                y=np.column_stack((x.real,x.imag))@m+offset
                return y[:,0]+1j*y[:,1]+.0002*(rng.normal(size=len(x))+1j*rng.normal(size=len(x)))
            # Identical measurements for every refresh policy, no future samples used.
            train=[acquire(r,t) for t in range(steps)]
            held=[acquire(h,t) for t in range(steps)]
            measured=[acquire(target,t) for t in range(steps)]
            c=fit(r,train[0]); sessions={p:Session(Limits(.01,1,.02,4,p)) for p in periods}
            def error(z): return float(np.max(np.abs(np.rad2deg(np.angle(z*np.conj(target))))))
            for i,y in enumerate(measured):
                t=i/hz
                static.append(error(c.correct(y)))
                for p,s in sessions.items():
                    q=rows[p]; q['total']+=1
                    if i%(p*hz)==0:
                        q['attempts']+=1; q['accepted']+=int(s.refresh(t,r,train[i],h,held[i])['accepted'])
                    z=s.correct(t,y)
                    if z is not None:
                        q['available']+=1; q['errors'].append(error(z))
        def metrics(x): return dict(max_deg=float(np.max(x)),p95_deg=float(np.quantile(x,.95))) if x else None
        result[str(rate)]={'static':metrics(static),'refresh':{str(p):{**{k:v for k,v in q.items() if k!='errors'},'phase':metrics(q['errors'])} for p,q in rows.items()}}
    return dict(seed=seed,trials_per_rate=trials,target_observation_hz=hz,scope='Synthetic rotation ramp and random walk; simultaneous ideal reference acquisitions at each refresh, no reference acquisition time cost; no device evidence.',results=result)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    with a.output.open('x') as f: json.dump(run(),f,indent=2,allow_nan=False);f.write('\n')
