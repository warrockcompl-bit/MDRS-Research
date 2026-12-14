"""Offline MIS2019 phase classification at a common single-channel alarm anchor.
No device access; additional simultaneous channels are an experimental upper-level
comparison, not proof of multi-frequency support in X-Terra Pro.
"""
import argparse, hashlib, io, json, zipfile
from pathlib import Path
import h5py
import numpy as np
from mis_target_id import LABELS, fit, predict, confusion
from mis_sample_benchmark import LABEL, KERNELS, SOILS
from mis_coin_benchmark import DEPTHS
FREQUENCIES=(b'4.77 kHz',b'12.40 kHz',b'18.12 kHz',b'28.61 kHz',b'49.59 kHz')
MODES={'single':1,'dual':2,'all':5}
MARGIN=.25  # exploratory, fixed before replay; never suppress detector alarm

def load(path):
    rows=[]
    with zipfile.ZipFile(path) as a:
        for name in sorted(a.namelist()):
            m=LABEL.fullmatch(name)
            if not m: continue
            if m[3] not in LABELS: continue
            with h5py.File(io.BytesIO(a.read(name))) as f:
                g=f['data']
                if tuple(g['block1_items'][:])!=FREQUENCIES: raise ValueError('unexpected frequencies')
                z=g['block1_values'][:]
            rows.append((*m.groups(),z))
    if not rows: raise ValueError('no matching sweeps')
    return rows

def features(z,axis):
    z=np.asarray(z)
    if z.ndim!=2 or z.shape[1]!=5 or len(z)<max(map(len,KERNELS)) or not np.isfinite(z).all(): raise ValueError('invalid sweep')
    bank=[np.convolve(z[:,0],k,'valid') for k in KERNELS]
    projections=[np.abs(r.real*axis[0]+r.imag*axis[1]) for r in bank]
    best=int(np.argmax([p.max() for p in projections])); idx=int(np.argmax(projections[best]))
    k=KERNELS[best]; window=z[idx:idx+len(k)]
    # All frequencies share the very same FIR support and time anchor.
    v=k[::-1]@window
    mag=np.abs(v)
    if np.any(mag==0): raise ValueError('undefined phase')
    u=(v/mag)**2
    x=np.column_stack((u.real,u.imag)).ravel()
    return {m:x[:2*n] for m,n in MODES.items()},float(projections[best][idx])

def binary(label):
    return None if label is None else ('coin' if label in LABELS[:2] else 'other')

def confidence(x,model):
    centers,scale=model
    d=np.sum(((centers-x)/scale)**2,axis=1)
    a,b=float(min(d[:2])),float(min(d[2:]))
    # Relative distance separation, not a calibrated probability.
    return abs(a-b)/max(a+b,1e-15)

def summarize(records,mode):
    out={}
    for key,rr in [('all',records)]+[(d,[r for r in records if r['depth']==d]) for d in DEPTHS]+[(s,[r for r in records if r['soil']==s]) for s in SOILS]:
        coins=[r for r in rr if binary(r['label'])=='coin']; others=[r for r in rr if binary(r['label'])=='other']
        def metrics(rs):
            correct=sum(binary(r['predictions'][mode])==binary(r['label']) for r in rs)
            confident=[r for r in rs if r['confidence'][mode] is not None and r['confidence'][mode]>=MARGIN]
            return {'n':len(rs),'correct':correct,'confident':len(confident),'confident_correct':sum(binary(r['predictions'][mode])==binary(r['label']) for r in confident)}
        out[key]={'all':metrics(rr),'coins':metrics(coins),'other':metrics(others)}
    return out

def evaluate(rows,frozen):
    out={}
    for protocol in ('held_soil','held_soil_and_depth'):
        records=[];folds=[]
        for soil in SOILS:
            ref=frozen['folds'][soil]; axis=ref['axis']; limit=ref['operating_points']['0.02']['limits']['projected']
            data=[features(r[3],axis) for r in rows]
            for depth in DEPTHS if protocol=='held_soil_and_depth' else (None,):
                train=[i for i,r in enumerate(rows) if r[0]!=soil and (depth is None or r[1]!=depth)]
                test=[i for i,r in enumerate(rows) if r[0]==soil and (depth is None or r[1]==depth)]
                assert not set(train)&set(test)
                models={m:fit([data[i][0][m] for i in train],[rows[i][2] for i in train]) for m in MODES}
                for i in test:
                    f,p=data[i];det=p>limit
                    records.append(dict(index=i,soil=soil,depth=rows[i][1],label=rows[i][2],detected=bool(det),predictions={m:predict(f[m],models[m]) if det else None for m in MODES},confidence={m:confidence(f[m],models[m]) if det else None for m in MODES}))
                folds.append(dict(soil=soil,depth=depth,train=len(train),test=len(test)))
        assert sorted(r['index'] for r in records)==list(range(len(rows)))
        out[protocol]=dict(folds=folds,records=records,confusion={m:confusion(records,m) for m in MODES},summary={m:summarize(records,m) for m in MODES})
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    frozen=json.loads(Path(__file__).with_name('mis_sample_v092.json').read_text())
    with a.archive.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=frozen['archive_sha256']:raise ValueError('archive hash mismatch')
    result=dict(archive_sha256=sha,frequencies=[x.decode() for x in FREQUENCIES],margin=MARGIN,protocols=evaluate(load(a.archive),frozen))
    with a.output.open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
if __name__=='__main__':main()
