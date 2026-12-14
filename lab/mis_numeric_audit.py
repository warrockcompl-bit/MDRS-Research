"""Frozen DSP robustness: quantization, clipping, DC offsets and missing rows.
Recorded I/Q is already processed; this is NOT an ADC or device model.
"""
import argparse, ctypes, hashlib, json, tempfile
from pathlib import Path
import numpy as np
from native_workspace import native_workspace
from mis_sample_benchmark import load, group, SOILS
from mis_stream_replay import ROOT, build, state, replay


def quantize(z, full_scale, bits):
    if not np.isfinite(full_scale) or full_scale <= 0 or not 2 <= bits <= 24:
        raise ValueError('invalid quantizer')
    x = np.column_stack((z.real, z.imag))
    if not np.isfinite(x).all(): raise ValueError('invalid input')
    levels = (1 << (bits-1))-1
    clipped = np.any(np.abs(x) > full_scale, axis=1)
    y = np.rint(np.clip(x/full_scale, -1., 1.)*levels)*(full_scale/levels)
    return y[:,0]+1j*y[:,1], int(clipped.sum())


def add_metric(out, key, hit, old, clipped, total):
    d = out.setdefault(key, dict(sweeps=0, alarms=0, added=0, lost=0, clipped_sweeps=0, clipped_rows=0, rows=0))
    d['sweeps']+=1; d['alarms']+=int(hit); d['added']+=int(hit and not old); d['lost']+=int(old and not hit)
    d['clipped_sweeps']+=int(clipped>0); d['clipped_rows']+=clipped; d['rows']+=total


def run(archive, lib):
    frozen=json.loads((ROOT/'mis_sample_v092.json').read_text())
    with archive.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=frozen['archive_sha256']: raise ValueError('digest mismatch')
    rows=load(archive)
    scales={}
    for held in SOILS:
        fit=[]
        for soil in SOILS:
            if soil==held: continue
            for dep in ('Flush','5cm','10cm'):
                fit.extend([z for s,d,t,z in rows if (s,d,t)==(soil,dep,'Empty')][::2])
        scales[held]=max(float(max(np.abs(z.real).max(),np.abs(z.imag).max())) for z in fit)
    metrics={}; samples=0
    for soil,dep,target,z in rows:
        f=frozen['folds'][soil]; axis=f['axis']; lim=f['operating_points']['0.02']['limits']['projected']; scale=scales[soil]
        _,a=replay(lib,state(lib,axis,lim),z); old=bool(a.any()); samples+=len(z)
        cases=[('baseline',z,0)]
        for multiplier in (1,4):
            for bits in (8,12,16,24):
                q,clip=quantize(z,scale*multiplier,bits);cases.append((f'q{bits}_range{multiplier}',q,clip))
        for multiplier in (1,100,10000):
            cases.append((f'dc{multiplier}',z+scale*multiplier*(1+1j),0))
        keys=(group(target),soil+'/'+group(target))+((dep,) if group(target)=='coins' else ())
        for key,x,clip in cases:
            hit=old if key=='baseline' else bool(replay(lib,state(lib,axis,lim),x)[1].any())
            out=metrics.setdefault(key,{})
            for k in keys: add_metric(out,k,hit,old,clip,len(z))
        p=len(z)//2; before=z[:p];after=z[p+16:]
        for key in ('gap16_bridge','gap16_reset'):
            st=state(lib,axis,lim); _,aa=replay(lib,st,before)
            if key=='gap16_reset':lib.mis_reset(ctypes.byref(st))
            _,bb=replay(lib,st,after);hit=bool(aa.any() or bb.any())
            out=metrics.setdefault(key,{})
            for k in keys: add_metric(out,k,hit,old,0,len(z)-16)
    return {'archive_sha256':sha,'sweeps':len(rows),'samples':samples,'scenarios':len(metrics),'training_blank_full_scale':scales,'scope':'Frozen v0.92 axes and thresholds; symmetric midtread quantizer after recording; independent I/Q clipping; artificial common DC offsets; fixed 16-row gap at midpoint; not hardware ADC or physical gap measurement. No tuning.','metrics':metrics}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    with native_workspace() as (d, load):r=run(a.archive,build(d/'mis.so',('-DMIS_EMBEDDED','-ffp-contract=off','-ffreestanding','-fno-builtin'), load=load))
    with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
    for key,m in r['metrics'].items(): print(key,[(g,m[g]['alarms'],m[g]['added'],m[g]['lost'],m[g]['clipped_sweeps']) for g in ('coins','empty','other_metal','10cm')])
if __name__=='__main__':main()
