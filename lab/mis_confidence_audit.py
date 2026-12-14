"""Selective causal ID audit; abstention is a display flag, not discrimination."""
import argparse, hashlib, json
from pathlib import Path
from mis_multifrequency_id import load, binary, LABELS, SOILS, MARGIN
from mis_causal_id import anchors
from specimen_generalization import fit_available, predict_available

POLICIES=('base32','margin32','agree8_32','agree8_32_margin')

def decide(p8,m8,p32,m32,policy):
    if policy not in POLICIES:raise ValueError('unknown policy')
    if p32 is None:return None
    if policy in ('agree8_32','agree8_32_margin') and (p8 is None or p8!=p32):return None
    if policy in ('margin32','agree8_32_margin') and (m32 is None or m32<MARGIN):return None
    return p32

def metrics(rs,policy):
    n=len(rs);out=[(r['truth'],r['decisions'][policy]) for r in rs]
    return dict(n=n,accepted=sum(p is not None for _,p in out),correct=sum(p==t for t,p in out),wrong=sum(p is not None and p!=t for t,p in out),abstain=sum(p is None for _,p in out),coin_called_other=sum(t=='coin' and p=='other' for t,p in out),other_called_coin=sum(t=='other' and p=='coin' for t,p in out))

def evaluate(rows,frozen,reference):
    out={}
    for protocol in ('held_soil','held_soil_and_specimen'):
        records=[];refmap={(r['index'],r['mode'],r['channels']):r for r in reference['protocols'][protocol]['records']}
        for soil in SOILS:
            f=frozen['folds'][soil];axis=f['axis'];limit=f['operating_points']['0.02']['limits']['projected']
            data_by_channel={c:[anchors(r[3],axis,limit,c) for r in rows] for c in (1,2)}
            for held in LABELS if protocol.endswith('specimen') else (None,):
                train=[i for i,r in enumerate(rows) if r[0]!=soil and r[2]!=held]
                test=[i for i,r in enumerate(rows) if r[0]==soil and (held is None or r[2]==held)]
                assert not set(train)&set(test)
                for c in (1,2):
                    data=data_by_channel[c]
                    models={}
                    for mode in ('8','32'):
                        valid=[i for i in train if data[i][1][mode] is not None]
                        models[mode]=fit_available([data[i][1][mode][0][:2*c] for i in valid],[rows[i][2] for i in valid])
                    for i in test:
                        pp=[]
                        for mode in ('8','32'):
                            a=data[i][1][mode];p,m=(None,None) if a is None else predict_available(a[0][:2*c],models[mode]);p=binary(p)
                            ref=refmap[i,mode,c]
                            if ref['prediction']!=p or ref['first_alarm']!=data[i][0]:raise ValueError('v101 mismatch')
                            pp.extend((p,m))
                        records.append(dict(index=i,channels=c,soil=soil,depth=rows[i][1],label=rows[i][2],truth=binary(rows[i][2]),first_alarm=data[i][0],decisions={p:decide(*pp,p) for p in POLICIES}))
        summary={}
        for c in (1,2):
            rr=[r for r in records if r['channels']==c];assert sorted(r['index'] for r in rr)==list(range(len(rows)))
            summary[str(c)]={p:{g:metrics(rs,p) for g,rs in [('all',rr),('coins',[r for r in rr if r['truth']=='coin']),('other',[r for r in rr if r['truth']=='other']),('deep_coins',[r for r in rr if r['truth']=='coin' and r['depth']=='10cm'])]} for p in POLICIES}
        out[protocol]=dict(summary=summary,records=records)
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    root=Path(__file__).parent;f=json.loads((root/'mis_sample_v092.json').read_text());r=json.loads((root/'mis_causal_id_v101.json').read_text())
    with a.archive.open('rb') as h:sha=hashlib.file_digest(h,'sha256').hexdigest()
    if sha!=f['archive_sha256'] or sha!=r['archive_sha256']:raise ValueError('archive hash mismatch')
    out=dict(archive_sha256=sha,margin=MARGIN,protocols=evaluate(load(a.archive),f,r))
    with a.output.open('x') as h:json.dump(out,h,indent=2,allow_nan=False);h.write('\n')
if __name__=='__main__':main()
