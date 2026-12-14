"""Between-sweep I/Q refresh with explicit blank-ground reference.
Chronology and drift are simulated; not autonomous tracking or external validation.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from mis_local_calibration import calibrate, peak, add, SEEDS, split
from mis_sample_benchmark import load, group, SOILS
from mis_calibration_stress import responses

N_REFRESH = 3
DRIFT = 1.2*np.exp(1j*np.deg2rad(1))
SCENARIOS = {'nominal':1+0j, 'drift':DRIFT, 'reverse_drift':.8*np.exp(-1j*np.deg2rad(1))}

def signature(z, axis):
    """Principal difference direction, modulo pi, and RMS on that direction."""
    d = z[20:] - z[:-20]
    a = np.column_stack((d.real,d.imag))
    w,v = np.linalg.eigh(a.T@a/len(a))
    if w[-1]<=0 or not np.isfinite(w).all(): raise ValueError('invalid reference')
    major = complex(-axis[1],axis[0]); u = complex(*v[:,-1]) / major
    return .5*np.angle(u*u), .5*np.log(w[-1])

def summary(zs, axis):
    if not len(zs): raise ValueError('empty refresh')
    return np.median(np.asarray([signature(z,axis) for z in zs]),axis=0)

def refresh(axis, limit, reference, fresh):
    delta, log_gain = summary(fresh,axis)-reference
    rot = complex(*axis)*np.exp(1j*delta)
    return np.array([rot.real,rot.imag]), float(limit*np.exp(log_gain))

def transformed(axis, limit, t):
    u=complex(*axis)*t/abs(t)
    return np.array([u.real,u.imag]), limit*abs(t)

def run(archive, prior):
    with archive.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=prior['archive_sha256']: raise ValueError('archive hash mismatch')
    rows=load(archive); rr=[responses(x[3]) for x in rows]; out=[]
    for seed in SEEDS:
        for soil in SOILS:
            ids=[i for i,x in enumerate(rows) if x[0]==soil]
            fit,cal,remaining=split([i for i in ids if rows[i][2]=='Empty'],seed)
            fresh,test=remaining[:N_REFRESH],remaining[N_REFRESH:]
            other=[i for i in ids if group(rows[i][2])=='other_metal']
            contam=int(np.random.default_rng(seed).choice(other))
            held=set(test)
            evaluation=[i for i in ids if i!=contam and (rows[i][2]!='Empty' or i in held)]
            axis,lim=calibrate([rows[i][3] for i in fit],[rr[i] for i in cal])
            ref=summary([rows[i][3] for i in fit],axis)
            scenarios={}
            for name,t in SCENARIOS.items():
                clean=[rows[i][3]*t for i in fresh]
                dirty=clean[:2]+[rows[contam][3]*t]
                params={'frozen':(axis,lim),'oracle':transformed(axis,lim,t),
                        'refresh_clean':refresh(axis,lim,ref,clean),
                        'refresh_contaminated':refresh(axis,lim,ref,dirty)}
                metrics={mode:{} for mode in params}
                for mode,(a,l) in params.items():
                    for i in evaluation:
                        label=group(rows[i][2]); hit=peak(rr[i]*t,a)>l
                        add(metrics[mode],label,hit)
                        if label=='coins':add(metrics[mode],'coins/'+rows[i][1],hit)
                scenarios[name]={'metrics':metrics,'parameters':{k:{'axis':a.tolist(),'limit':l} for k,(a,l) in params.items()}}
            out.append({'seed':seed,'soil':soil,'fit':fit.tolist(),'cal':cal.tolist(),'refresh':fresh.tolist(),'test':test.tolist(),'contaminant':contam,'scenarios':scenarios})
    return {'archive_sha256':sha,'sweeps':len(rows),'refresh_count':N_REFRESH,'records':out}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    prior=json.loads(Path(__file__).with_name('mis_sample_v092.json').read_text())
    r=run(a.archive,prior)
    with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
if __name__=='__main__':main()
