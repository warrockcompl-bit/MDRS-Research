"""Exploratory four-object identification on MIS2019, no position or device access.
Frozen v0.92 detection; classifiers trained on other soils (and optionally depths).
One feature vector per sweep; whole-sweep peak selection is offline, not streaming.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from mis_sample_benchmark import load, KERNELS, SOILS
from mis_coin_benchmark import DEPTHS

LABELS = ('10Cent','1Euro','BallBearing','RingPull')
MODES = ('amplitude','peak_phase','pooled_phase','combined')

def features(z, axis):
    """Select strongest frozen projected FIR response; recover complex phase.
    Double-angle removes the 180-degree ambiguity of FIR lobe polarity.
    Pool only the central 9 valid response samples (offline).
    """
    if len(z)<max(map(len,KERNELS)): raise ValueError('short sweep')
    if not np.isfinite(z).all(): raise ValueError('nonfinite signal')
    bank=[np.convolve(z,k,'valid') for k in KERNELS]
    projections=[np.abs(r.real*axis[0]+r.imag*axis[1]) for r in bank]
    best=int(np.argmax([p.max() for p in projections])); idx=int(np.argmax(projections[best]))
    r=bank[best]; v=r[idx]; peak=float(projections[best][idx])
    if abs(v)==0 or peak==0: raise ValueError('zero signal')
    unit=(v/abs(v))**2
    w=r[max(0,idx-4):idx+5]; energy=np.sum(np.abs(w)**2)
    pooled=np.sum(w*w)/energy
    amp=np.log(peak)
    return {'amplitude':np.array([amp]),'peak_phase':np.array([unit.real,unit.imag]),
            'pooled_phase':np.array([pooled.real,pooled.imag]),
            'combined':np.array([amp,pooled.real,pooled.imag])},peak

def fit(x,y):
    """Fixed standardized nearest object centroid; no hyperparameter tuning."""
    x=np.asarray(x);y=np.asarray(y)
    if not np.isfinite(x).all() or set(y)!=set(LABELS): raise ValueError('invalid training set')
    scale=np.std(x,axis=0);scale=np.where(scale>1e-12,scale,1.)
    centers=np.array([x[y==label].mean(axis=0) for label in LABELS])
    return centers,scale

def predict(x, model):
    centers,scale=model
    return LABELS[int(np.argmin(np.sum(((centers-x)/scale)**2,axis=1)))]

def confusion(records, mode):
    m=np.zeros((4,5),dtype=int) # last column: no detection
    for r in records:
        p=r['predictions'][mode]; m[LABELS.index(r['label']),4 if p is None else LABELS.index(p)]+=1
    return m.tolist()

def evaluate(rows, frozen):
    result={}
    ids=[i for i,r in enumerate(rows) if r[2] in LABELS]
    for protocol in ('held_soil','held_soil_and_depth'):
        rec=[]; folds=[]
        for soil in SOILS:
            ref=frozen['folds'][soil]; axis=ref['axis']; limit=ref['operating_points']['0.02']['limits']['projected']
            data={i:features(rows[i][3],axis) for i in ids}
            for depth in (DEPTHS if protocol=='held_soil_and_depth' else (None,)):
                train=[i for i in ids if rows[i][0]!=soil and (depth is None or rows[i][1]!=depth)]
                test=[i for i in ids if rows[i][0]==soil and (depth is None or rows[i][1]==depth)]
                assert not set(train)&set(test)
                models={mode:fit([data[i][0][mode] for i in train],[rows[i][2] for i in train]) for mode in MODES}
                for i in test:
                    f,p=data[i]; detected=p>limit
                    rec.append({'index':i,'soil':soil,'depth':rows[i][1],'label':rows[i][2], 'detected':bool(detected),
                                'predictions':{m:predict(f[m],models[m]) if detected else None for m in MODES}})
                folds.append({'soil':soil,'depth':depth,'train':len(train),'test':len(test)})
        assert sorted(r['index'] for r in rec)==ids
        result[protocol]={'folds':folds,'records':rec,'confusion':{m:confusion(rec,m) for m in MODES}}
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    frozen=json.loads(Path(__file__).with_name('mis_sample_v092.json').read_text())
    with a.archive.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=frozen['archive_sha256']:raise ValueError('archive hash mismatch')
    r={'archive_sha256':sha,'labels':list(LABELS),'protocols':evaluate(load(a.archive),frozen)}
    with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
if __name__=='__main__':main()
