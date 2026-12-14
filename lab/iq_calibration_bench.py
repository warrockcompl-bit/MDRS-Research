"""Deterministic synthetic held-reference experiment, not hardware validation."""
import argparse
import json
from pathlib import Path
import numpy as np
from iq_affine_calibration import fit, validate


def transfer(z,m,b):
    y=np.column_stack((z.real,z.imag))@m+b
    return y[:,0]+1j*y[:,1]


def run(seed=126, trials=100):
    rng=np.random.default_rng(seed)
    train=np.tile(np.exp(1j*np.arange(8)*np.pi/4),8)
    # Different phases and amplitudes from fitting references.
    test=(np.linspace(.1,1,32)*np.exp(1j*(np.arange(32)+.37)*2*np.pi/32))
    results={}
    for noise in (0.,.0001,.001,.01):
        rows=[]
        for _ in range(trials):
            angle=rng.uniform(-10,10)*np.pi/180
            m=np.array([[np.cos(angle),np.sin(angle)],[-np.sin(angle),np.cos(angle)]])@np.diag(rng.uniform(.8,1.2,2))
            m+=rng.uniform(-.04,.04,(2,2)); b=rng.uniform(-.05,.05,2)
            def acquire(z):
                return transfer(z,m,b)+noise*(rng.normal(size=len(z))+1j*rng.normal(size=len(z)))
            c=fit(train,acquire(train)); y=acquire(test)
            raw=np.abs(np.rad2deg(np.angle(y*np.conj(test))))
            v=validate(c,test,y,min_amplitude=.01)
            drift=validate(c,test,acquire(test*np.exp(1j*np.deg2rad(5))),min_amplitude=.01)
            rows.append((raw.max(),v['max_phase_deg'],v['rms_phase_deg'],drift['max_phase_deg']))
        a=np.asarray(rows)
        results[str(noise)]={name:dict(median=float(np.median(a[:,i])),maximum=float(a[:,i].max())) for i,name in enumerate(('raw_max_phase_deg','corrected_max_phase_deg','corrected_rms_phase_deg','post_calibration_drift_max_phase_deg'))}
    return dict(seed=seed,trials_per_noise=trials,fit_samples=64,held_samples=32,scope='Static affine synthetic distortion; independent simulated noise, known references, no detector evidence.',results=results)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    with a.output.open('x') as f:json.dump(run(),f,indent=2,allow_nan=False);f.write('\n')
