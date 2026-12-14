"""Exploratory held-specimen validation on MIS2019 and Zenodo MPT.
Frozen detection; no threshold or frequency tuning, no device access.
"""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import numpy as np
from mis_multifrequency_id import load, features, MODES, binary, LABELS, SOILS, summarize
from mpt_spectral_audit import audit, FREQ


def fit_available(x, y):
    x, y = np.asarray(x), np.asarray(y)
    labels = tuple(l for l in LABELS if l in y)
    if x.ndim != 2 or not np.isfinite(x).all() or set(map(binary, labels)) != {'coin','other'}:
        raise ValueError('both categories required')
    scale = np.std(x, axis=0)
    return labels, np.stack([x[y == l].mean(axis=0) for l in labels]), np.where(scale > 1e-12, scale, 1.)


def predict_available(x, model):
    labels, centers, scale = model
    d = np.sum(((centers-x)/scale)**2, axis=1)
    a = min(v for l,v in zip(labels,d) if binary(l)=='coin')
    b = min(v for l,v in zip(labels,d) if binary(l)=='other')
    return labels[int(np.argmin(d))], float(abs(a-b)/max(a+b,1e-15))


def evaluate_mis(rows, frozen):
    out = {}
    for protocol in ('held_soil','held_soil_and_specimen'):
        records, folds = [], []
        for soil in SOILS:
            ref = frozen['folds'][soil]
            axis, limit = ref['axis'], ref['operating_points']['0.02']['limits']['projected']
            data = [features(r[3],axis) for r in rows]
            for held in (LABELS if protocol.endswith('specimen') else (None,)):
                train = [i for i,r in enumerate(rows) if r[0]!=soil and r[2]!=held]
                test = [i for i,r in enumerate(rows) if r[0]==soil and (held is None or r[2]==held)]
                assert not set(train)&set(test)
                assert held is None or all(rows[i][2]!=held for i in train)
                models = {m:fit_available([data[i][0][m] for i in train],[rows[i][2] for i in train]) for m in MODES}
                for i in test:
                    f,p = data[i]; det = p>limit
                    pred = {m:predict_available(f[m],models[m]) if det else (None,None) for m in MODES}
                    records.append(dict(index=i,soil=soil,depth=rows[i][1],label=rows[i][2],detected=bool(det),predictions={m:p[0] for m,p in pred.items()},confidence={m:p[1] for m,p in pred.items()}))
                folds.append(dict(soil=soil,held_specimen=held,train=len(train),test=len(test)))
        records.sort(key=lambda r:r['index'])
        assert [r['index'] for r in records]==list(range(len(rows)))
        out[protocol] = dict(folds=folds,records=records,summary={m:summarize(records,m) for m in MODES},by_specimen={m:{l:sum(binary(r['predictions'][m])==binary(l) for r in records if r['label']==l) for l in LABELS} for m in MODES})
    return out


def circular_delta(a,b):
    return np.abs((np.asarray(a)-np.asarray(b)+180)%360-180)


def evaluate_mpt(source):
    names=source['objects']; phase=np.array([source['trace_phase_deg'][n] for n in names]); coin=np.array([not n.startswith('key') for n in names])
    modes={'5k':[0],'8k':[1],'10k':[2],'15k':[3],'5_10':[0,2],'5_15':[0,3],'10_15':[2,3],'park_field':[0,2,3],'all_four':[0,1,2,3]}
    pairs=[(i,j) for i,j in itertools.combinations(range(len(names)),2) if coin[i] or coin[j]]
    out={}
    for m,cols in modes.items():
        p=phase[:,cols]; d=circular_delta(p[:,None,:],p[None,:,:]); gaps=[float(d[i,j].max()) for i,j in pairs]
        # If each object's phase error is bounded by epsilon per frequency,
        # uncertainty boxes overlap when max gap <= 2*epsilon.
        eps=(.5,1.,2.,5.)
        possible={str(e):sum(g<=2*e for g in gaps) for e in eps}
        dist=np.mean(d*d,axis=2); np.fill_diagonal(dist,np.inf)
        near=np.argmin(dist,axis=1); pred=coin[near]
        out[m]=dict(frequencies_hz=FREQ[cols].tolist(),possible_overlap_pairs=possible,closest_gap_deg=min(gaps),coin_correct=int(np.sum(pred&coin)),key_correct=int(np.sum(~pred&~coin)),nearest={n:names[j] for n,j in zip(names,near)})
    return dict(n=len(names),coin_count=int(coin.sum()),key_count=int((~coin).sum()),pairs=len(pairs),modes=out)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mis',type=Path);p.add_argument('mpt',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    frozen=json.loads(Path(__file__).with_name('mis_sample_v092.json').read_text())
    with a.mis.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=frozen['archive_sha256']:raise ValueError('MIS hash mismatch')
    mpt=audit(a.mpt)
    result=dict(mis_sha256=sha,mpt_md5=mpt['archive_md5'],mis=evaluate_mis(load(a.mis),frozen),mpt=evaluate_mpt(mpt))
    with a.output.open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
if __name__=='__main__':main()
