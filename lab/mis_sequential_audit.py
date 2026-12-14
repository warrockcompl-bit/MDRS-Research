"""Counterfactual disjoint-window frequency switching on simultaneous MIS traces.
Assumes perfect switching and no settling artifact; not a device capability test.
"""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from mis_multifrequency_id import load, binary, LABELS, SOILS
from mis_sample_benchmark import KERNELS
from mis_causal_id import anchors
from specimen_generalization import fit_available,predict_available
from mis_confidence_audit import metrics
GAPS=(0,16,64)
MODES=('single','simultaneous',*(f'sequential_{g}' for g in GAPS))

def feature_windows(z,axis,limit):
    first,aa=anchors(z,axis,limit,1);out=dict.fromkeys(MODES);delays={}
    if first is None or aa['32'] is None:return first,out,delays
    feat,t,b=aa['32']; k=KERNELS[b]; deadline=first+32
    out['single']=feat[:2];delays['single']=32
    if z.shape[1]<2:return first,out,delays
    if np.isfinite(z[:deadline+1,1]).all():
        _,dual=anchors(z[:deadline+1],axis,limit,2)
        if dual['32'] is not None:
            out['simultaneous']=dual['32'][0];delays['simultaneous']=32
    for gap in GAPS:
        start=deadline+1+gap;end=start+len(k)
        if end>len(z) or not np.isfinite(z[start:end,1]).all():continue
        v=k[::-1]@z[start:end,1]
        if abs(v)==0:continue
        u=(v/abs(v))**2
        key=f'sequential_{gap}';out[key]=np.r_[feat[:2],u.real,u.imag];delays[key]=end-1-first
    return first,out,delays

def evaluate(rows,frozen,reference):
    out={}
    for protocol in ('held_soil','held_soil_and_specimen'):
        records=[];refmap={(r['index'],r['channels']):r for r in reference['protocols'][protocol]['records'] if r['mode']=='32'}
        for soil in SOILS:
            ref=frozen['folds'][soil];axis=ref['axis'];limit=ref['operating_points']['0.02']['limits']['projected']
            data=[feature_windows(r[3],axis,limit) for r in rows]
            for held in LABELS if protocol.endswith('specimen') else (None,):
                train=[i for i,r in enumerate(rows) if r[0]!=soil and r[2]!=held];test=[i for i,r in enumerate(rows) if r[0]==soil and (held is None or r[2]==held)]
                assert not set(train)&set(test)
                models={}
                for m in MODES:
                    valid=[i for i in train if data[i][1][m] is not None]
                    models[m]=fit_available([data[i][1][m] for i in valid],[rows[i][2] for i in valid])
                for i in test:
                    first,features,delays=data[i];pred={m:None if features[m] is None else binary(predict_available(features[m],models[m])[0]) for m in MODES}
                    for c,m in ((1,'single'),(2,'simultaneous')):
                        r=refmap[i,c]
                        if pred[m]!=r['prediction'] or first!=r['first_alarm']:raise ValueError('v101 mismatch')
                    records.append(dict(index=i,truth=binary(rows[i][2]),label=rows[i][2],soil=soil,depth=rows[i][1],first_alarm=first,decisions=pred,delays=delays))
        assert sorted(r['index'] for r in records)==list(range(len(rows)))
        summary={}
        for m in MODES:
            d=[r['delays'][m] for r in records if m in r['delays']]
            summary[m]=dict(**{g:metrics(rs,m) for g,rs in [('all',records),('coins',[r for r in records if r['truth']=='coin']),('other',[r for r in records if r['truth']=='other']),('deep_coins',[r for r in records if r['truth']=='coin' and r['depth']=='10cm'])]},delay_samples=dict(min=min(d),median=float(np.median(d)),max=max(d)))
        out[protocol]=dict(summary=summary,records=records)
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();root=Path(__file__).parent
    f=json.loads((root/'mis_sample_v092.json').read_text());r=json.loads((root/'mis_causal_id_v101.json').read_text())
    with a.archive.open('rb') as h:sha=hashlib.file_digest(h,'sha256').hexdigest()
    if sha!=f['archive_sha256'] or sha!=r['archive_sha256']:raise ValueError('archive hash mismatch')
    out=dict(archive_sha256=sha,gaps=GAPS,protocols=evaluate(load(a.archive),f,r))
    with a.output.open('x') as h:json.dump(out,h,indent=2,allow_nan=False);h.write('\n')
if __name__=='__main__':main()
