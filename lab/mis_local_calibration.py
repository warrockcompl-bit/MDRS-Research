"""Exploratory blank-only local calibration, fixed FIR, no target fitting.
Repeated splits of MIS2019 are sensitivity checks, not independent trials.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from mis_sample_benchmark import load, group, fit_axis, SOILS
from mis_calibration_stress import responses
from mis_coin_benchmark import threshold

SEEDS = (95, 195, 295, 395, 495)
N_AXIS, N_LIMIT = 12, 24
SCENARIOS = {'nominal': (1+0j, 1+0j),
             'common_shift': (1.2*np.exp(1j*np.deg2rad(1)),)*2,
             'post_calibration_drift': (1+0j, 1.2*np.exp(1j*np.deg2rad(1)))}

def split(blanks, seed):
    if len(blanks) <= N_AXIS+N_LIMIT: raise ValueError('insufficient blanks')
    ids = np.random.default_rng(seed).permutation(blanks)
    return ids[:N_AXIS], ids[N_AXIS:N_AXIS+N_LIMIT], ids[N_AXIS+N_LIMIT:]

def peak(r, axis):
    return float(np.max(np.abs(r.real*axis[0]+r.imag*axis[1])))

def calibrate(zfit, rcal, transform=1+0j):
    axis=fit_axis([z*transform for z in zfit])
    lim=threshold([peak(r*transform,axis) for r in rcal],.05)
    if not np.isfinite(lim) or lim<=0: raise ValueError('invalid threshold')
    return axis,lim

def add(counter,key,hit):
    c=counter.setdefault(key,[0,0]);c[0]+=int(hit);c[1]+=1

def run(archive, frozen):
    with archive.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=frozen['archive_sha256']: raise ValueError('archive hash mismatch')
    rows=load(archive); rr=[responses(x[3]) for x in rows]
    records=[]
    for seed in SEEDS:
        for soil in SOILS:
            ids=[i for i,x in enumerate(rows) if x[0]==soil]
            blanks=[i for i in ids if rows[i][2]=='Empty']
            fit,cal,test=split(blanks,seed)
            held=set(test); evaluation=[i for i in ids if rows[i][2]!='Empty' or i in held]
            ref=frozen['folds'][soil]; refaxis=ref['axis']; reflim=ref['operating_points']['0.02']['limits']['projected']
            scenarios={}
            for name,(calshift,evalshift) in SCENARIOS.items():
                axis,lim=calibrate([rows[i][3] for i in fit],[rr[i] for i in cal],calshift)
                modes={'local':{},'frozen':{}}
                for i in evaluation:
                    r=rr[i]*evalshift; label=group(rows[i][2]); keys=[label]
                    if label=='coins':keys.append('coins/'+rows[i][1])
                    for k in keys:
                        add(modes['local'],k,peak(r,axis)>lim)
                        add(modes['frozen'],k,peak(r,refaxis)>reflim)
                scenarios[name]={'axis':axis.tolist(),'limit':lim,'metrics':modes}
            if scenarios['nominal']['metrics']['local']!=scenarios['common_shift']['metrics']['local']:
                raise AssertionError('common rotation/gain invariance failed')
            records.append({'seed':seed,'soil':soil,'fit_indices':fit.tolist(),'cal_indices':cal.tolist(),'test_blank_indices':test.tolist(),'scenarios':scenarios})
    return {'archive_sha256':sha,'seeds':list(SEEDS),'sweeps':len(rows),'axis_blanks':N_AXIS,'threshold_blanks':N_LIMIT,'alpha':.05,'records':records}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    frozen=json.loads(Path(__file__).with_name('mis_sample_v092.json').read_text())
    result=run(a.archive,frozen)
    with a.output.open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
if __name__=='__main__':main()
