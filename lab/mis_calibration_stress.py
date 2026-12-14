"""Frozen v0.92 detector: phase/gain calibration stress on measured MIS2019.
No fitting, threshold selection, target localization, or new acquisition.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from mis_sample_benchmark import KERNELS, load, group

ANGLES = (-5., -2., -1., -.5, -.25, -.1, 0., .1, .25, .5, 1., 2., 5.)
GAINS = (.5, .8, 1., 1.2, 2.)
SCENARIOS = tuple((a, 1.) for a in ANGLES) + tuple((0., g) for g in GAINS if g != 1.) + tuple((a,g) for a in (-1.,1.) for g in (.8,1.2))

def rotated(axis, degrees):
    a,b = axis
    t = math.radians(degrees)
    return np.array([a*math.cos(t)-b*math.sin(t), a*math.sin(t)+b*math.cos(t)])

def responses(z):
    # Linear filtering commutes with a fixed projection. Preserve signed I/Q.
    return np.concatenate([np.convolve(z,k,'valid') for k in KERNELS])

def peaks(r, axis, scenarios=SCENARIOS):
    if not np.isfinite(r).all() or not len(r): raise ValueError('invalid response')
    a=np.array([rotated(axis,d)*g for d,g in scenarios])
    return np.max(np.abs(r.real[:,None]*a[:,0]+r.imag[:,None]*a[:,1]),axis=0)

def run(archive, frozen):
    with archive.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=frozen['archive_sha256']: raise ValueError('archive hash mismatch')
    out=[{'angle_deg':d,'gain':g,'pooled':{},'by_soil':{},'coin_by_depth':{}} for d,g in SCENARIOS]
    rows=load(archive)
    for soil,depth,target,z in rows:
        fold=frozen['folds'][soil]; lim=fold['operating_points']['0.02']['limits']['projected']
        for item, hit in zip(out,peaks(responses(z),fold['axis'])>lim):
            label=group(target)
            pairs=[(item['pooled'],label),(item['by_soil'],soil+'/'+label)]
            if label=='coins': pairs.append((item['coin_by_depth'],depth))
            for counter,key in pairs:
                c=counter.setdefault(key,[0,0]);c[0]+=int(hit);c[1]+=1
    baseline=next(x for x in out if x['angle_deg']==0 and x['gain']==1)
    expected=frozen['pooled']['0.02']['projected']
    if any(v!=expected[k] for k,v in baseline['pooled'].items()): raise ValueError('baseline mismatch')
    if any(v!=expected[k] for k,v in baseline['coin_by_depth'].items()): raise ValueError('depth baseline mismatch')
    for s,fold in frozen['folds'].items():
        ref=fold['operating_points']['0.02']['metrics']['projected']
        if any(v!=ref[k.split('/')[1]] for k,v in baseline['by_soil'].items() if k.startswith(s+'/')): raise ValueError('soil baseline mismatch')
    return {'archive_sha256':sha,'sweeps':len(rows),'scenario_count':len(out),'evaluations':len(rows)*len(out),'baseline_matches_v092':True,'scenarios':out}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    frozen=json.loads(Path(__file__).with_name('mis_sample_v092.json').read_text())
    result=run(a.archive,frozen)
    with a.output.open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
if __name__=='__main__':main()
