"""Replay causal Target-ID anchors against frozen MIS2019 detector; no firmware access."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from mis_multifrequency_id import load, binary, LABELS, SOILS
from mis_sample_benchmark import KERNELS
from specimen_generalization import fit_available, predict_available

DELAYS=(0,8,32,64)
MODES=tuple(map(str,DELAYS))+('oracle',)

def anchors(z, axis, limit, channels=2):
    z=np.asarray(z)
    if type(channels) is not int or channels not in (1,2):
        raise ValueError("channels must be 1 or 2")
    if z.ndim!=2 or z.shape[1] not in (1,2,5) or z.shape[1]<channels or not np.isfinite(z[:,:channels]).all() or not np.isfinite(limit) or limit<0:
        raise ValueError('invalid input')
    if channels == 1:
        z = np.ascontiguousarray(z[:, :1])
    # Align FIR outputs to the actual time at which their last input arrives.
    scores=np.full((len(KERNELS),len(z)),-np.inf)
    for b,k in enumerate(KERNELS):
        if len(z)>=len(k):
            r=np.convolve(z[:,0],k,'valid')
            scores[b,len(k)-1:]=np.abs(r.real*axis[0]+r.imag*axis[1])
    hit=np.flatnonzero(np.max(scores,axis=0)>limit)
    if not len(hit): return None,{m:None for m in MODES}
    first=int(hit[0]); out={}
    for mode in MODES:
        end=len(z)-1 if mode=='oracle' else first+int(mode)
        if end>=len(z): out[mode]=None;continue
        b,t=np.unravel_index(np.argmax(scores[:,:end+1]),(len(KERNELS),end+1))
        k=KERNELS[b]; v=k[::-1]@z[t-len(k)+1:t+1,:channels]; mag=np.abs(v)
        if np.any(mag==0): out[mode]=None;continue
        u=(v/mag)**2
        out[mode]=(np.column_stack((u.real,u.imag)).ravel(),int(t),int(b))
    return first,out

def evaluate(rows,frozen):
    out={}
    for protocol in ('held_soil','held_soil_and_specimen'):
        records=[]
        for soil in SOILS:
            ref=frozen['folds'][soil];axis=ref['axis'];limit=ref['operating_points']['0.02']['limits']['projected']
            data_by_channel={c:[anchors(r[3],axis,limit,c) for r in rows] for c in (1,2)}
            for held in LABELS if protocol.endswith('specimen') else (None,):
                train=[i for i,r in enumerate(rows) if r[0]!=soil and r[2]!=held]
                test=[i for i,r in enumerate(rows) if r[0]==soil and (held is None or r[2]==held)]
                for mode in MODES:
                    for channels in (1,2):
                        data=data_by_channel[channels]
                        valid=[i for i in train if data[i][1][mode] is not None]
                        model=fit_available([data[i][1][mode][0][:2*channels] for i in valid],[rows[i][2] for i in valid])
                        for i in test:
                            first,aa=data[i];a=aa[mode]
                            pred=None if a is None else predict_available(a[0][:2*channels],model)[0]
                            records.append(dict(index=i,soil=soil,depth=rows[i][1],label=rows[i][2],mode=mode,channels=channels,first_alarm=first,anchor=None if a is None else a[1],prediction=binary(pred)))
        summary={}
        for m in MODES:
            for c in (1,2):
                rr=[r for r in records if r['mode']==m and r['channels']==c]
                assert sorted(r['index'] for r in rr)==list(range(len(rows)))
                def metrics(rs):
                    return dict(n=len(rs),available=sum(r['prediction'] is not None for r in rs),correct=sum(r['prediction']==binary(r['label']) for r in rs))
                summary[f'{m}_{c}']={key:metrics(rs) for key,rs in [('all',rr),('coins',[r for r in rr if binary(r['label'])=='coin']),('other',[r for r in rr if binary(r['label'])=='other']),('coins_10cm',[r for r in rr if binary(r['label'])=='coin' and r['depth']=='10cm'])]}
        out[protocol]=dict(summary=summary,records=records)
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    frozen=json.loads(Path(__file__).with_name('mis_sample_v092.json').read_text())
    with a.archive.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=frozen['archive_sha256']:raise ValueError('archive hash mismatch')
    r=dict(archive_sha256=sha,delays_samples=DELAYS,protocols=evaluate(load(a.archive),frozen))
    with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
if __name__=='__main__':main()
