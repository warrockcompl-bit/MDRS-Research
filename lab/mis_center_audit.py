"""Compare optional DC-centered FIR with frozen implementation; no tuning."""
import argparse, hashlib, io, json, zipfile
from pathlib import Path
import h5py
import numpy as np
from native_workspace import native_workspace
from mis_stream_replay import ROOT, NAME, build, state, replay
from mis_sample_benchmark import LABEL, group
from mis_numeric_audit import add_metric

FLAGS=('-DMIS_EMBEDDED','-ffp-contract=off','-ffreestanding','-fno-builtin')

def run(archive, base, candidate):
    frozen=json.loads((ROOT/'mis_sample_v092.json').read_text())
    stress=json.loads((ROOT/'mis_numeric_v104.json').read_text())
    with archive.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=frozen['archive_sha256'] or sha!=stress['archive_sha256']:raise ValueError('digest mismatch')
    out={str(d):{'groups':{},'max_score_delta':0.,'sample_alarm_differences':0,'sweep_alarm_differences':0,'max_score_delta_vs_nominal_candidate':0.} for d in (0,100,10000)}; n=0; samples=0
    with zipfile.ZipFile(archive) as arc:
        for name in sorted(arc.namelist()):
            soil,dep,target=NAME.fullmatch(name).groups();fold=frozen['folds'][soil];axis=fold['axis'];lim=fold['operating_points']['0.02']['limits']['projected'];scale=stress['training_blank_full_scale'][soil]
            with h5py.File(io.BytesIO(arc.read(name))) as f:
                assert f['data/block1_items'][0]==b'4.77 kHz';z=f['data/block1_values'][:,0]
            n+=1;samples+=len(z); nominal,na=replay(base,state(base,axis,lim),z); old=bool(na.any());c0=None
            for d in (0,100,10000):
                x=z+d*scale*(1+1j);a,b=replay(base,state(base,axis,lim),x);c,e=replay(candidate,state(candidate,axis,lim),x)
                if d==0:c0=c
                rec=out[str(d)];rec['max_score_delta']=max(rec['max_score_delta'],float(np.max(np.abs(a-c))));rec['sample_alarm_differences']+=int(np.count_nonzero(b!=e));rec['sweep_alarm_differences']+=int(bool(b.any())!=bool(e.any()));rec['max_score_delta_vs_nominal_candidate']=max(rec['max_score_delta_vs_nominal_candidate'],float(np.max(np.abs(c-c0))))
                for k in ('all',target)+((group(target),soil+'/'+group(target)) if LABEL.fullmatch(name) else ()):
                    add_metric(rec['groups'],k,bool(e.any()),old,0,len(z))
    return {'archive_sha256':sha,'sweeps':n,'samples':samples,'scope':'optional MIS_CENTERED; all 1669 sweeps; compare same input to baseline and sweep decisions to unperturbed baseline; no threshold adjustment; synthetic offsets in recorded data units','results':out}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    with native_workspace() as (d, load):r=run(a.archive,build(d/'base.so',FLAGS, load=load),build(d/'center.so',FLAGS+('-DMIS_CENTERED',), load=load))
    with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
    for d,v in r['results'].items():print(d,{k:x for k,x in v.items() if k!='groups'}, {k:v['groups'][k] for k in ('coins','empty','other_metal')})
if __name__=='__main__':main()
