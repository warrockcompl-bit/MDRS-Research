"""Fixed-bank sensitivity to row subsampling, not a physical sample-rate simulation."""
import argparse, hashlib, io, json, zipfile
from pathlib import Path
import h5py
import numpy as np
from native_workspace import native_workspace
from mis_stream_replay import ROOT, NAME, build, state, replay
from mis_sample_benchmark import LABEL, group

def run(archive,lib):
    frozen=json.loads((ROOT/'mis_sample_v092.json').read_text())
    with archive.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=frozen['archive_sha256']:raise ValueError('digest mismatch')
    results={str(d):{'groups':{},'by_soil':{},'too_short_full_bank':0} for d in (1,2,4)}
    with zipfile.ZipFile(archive) as arc:
        for name in sorted(arc.namelist()):
            if not LABEL.fullmatch(name):continue
            soil,depth,target=NAME.fullmatch(name).groups();fold=frozen['folds'][soil];axis=fold['axis'];limit=fold['operating_points']['0.02']['limits']['projected']
            with h5py.File(io.BytesIO(arc.read(name))) as f:
                assert f['data/block1_items'][0]==b'4.77 kHz';z=f['data/block1_values'][:,0]
            for d in (1,2,4):
                rec=results[str(d)];hits=[]
                for offset in range(d):
                    sub=z[offset::d];rec['too_short_full_bank']+=len(sub)<193
                    _,a=replay(lib,state(lib,axis,limit),sub);hits.append(bool(a.any()))
                for counts,key in [(rec['groups'],group(target)),(rec['by_soil'],soil+'/'+group(target))]:
                    v=counts.setdefault(key,{'sweeps':0,'all_offsets_alarm':0,'any_offset_alarm':0,'offset0_alarm':0});v['sweeps']+=1;v['all_offsets_alarm']+=all(hits);v['any_offset_alarm']+=any(hits);v['offset0_alarm']+=hits[0]
    return {'sha256':sha,'scope':'row subsampling without antialiasing; changes effective window width and startup; not physical sample-rate simulation; same threshold and axis; no tuning','results':results}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    with native_workspace() as (d, load):r=run(a.archive,build(d/'mis.so',('-DMIS_EMBEDDED','-ffp-contract=off','-ffreestanding','-fno-builtin'), load=load))
    with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
    for k,v in r['results'].items():print(k,v['groups'],v['too_short_full_bank'])
if __name__=='__main__':main()
