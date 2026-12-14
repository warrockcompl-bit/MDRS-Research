"""Frozen FIR-bank ablation and spatial latency audit on MIS2019.
Position is evaluation metadata only; no target coordinates or time stamps.
"""
import argparse, hashlib, io, json, zipfile
from pathlib import Path
import h5py
import numpy as np
from native_workspace import native_workspace
from mis_sample_benchmark import KERNELS, LABEL, group
from mis_stream_replay import NAME, ROOT, build, state, replay

BANKS={'49':(0,), '49+97':(0,1), 'full':(0,1,2)}
WIDTHS=tuple(map(len,KERNELS))

def responses(z,axis):
    x=z.real*axis[0]+z.imag*axis[1]
    r=np.zeros((3,len(z)))
    for j,k in enumerate(KERNELS):
        if len(x)>=len(k):r[j,len(k)-1:]=np.abs(np.convolve(x,k,'valid'))
    return r

def first_alarm(r,limit,indices):
    rr=r[list(indices)]; hits=np.flatnonzero(np.max(rr,axis=0)>limit)
    if not len(hits):return None
    t=int(hits[0]); j=indices[int(np.argmax(rr[:,t]))]
    return t,j

def path_lengths(p):
    p=np.asarray(p,dtype=float)
    if p.ndim!=2 or p.shape[1]!=3 or not np.isfinite(p).all():raise ValueError('invalid positions')
    return np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]

def center_travel(p,arc,t,j):
    half=(WIDTHS[j]-1)//2
    if t<2*half:raise ValueError('incomplete window')
    return dict(path_cm=float(arc[t]-arc[t-half]), displacement_cm=float(np.linalg.norm(p[t]-p[t-half])), window_path_cm=float(arc[t]-arc[t-2*half]))

def stats(x):
    return dict(n=len(x),median=float(np.median(x)),p95=float(np.quantile(x,.95)),maximum=float(max(x))) if len(x) else {'n':0}

def run(archive,lib):
    frozen=json.loads((ROOT/'mis_sample_v092.json').read_text())
    with archive.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha!=frozen['archive_sha256']:raise ValueError('archive hash mismatch')
    counts={}; by_soil={}; delay={}; winners={}; winners_by_depth={}; spatial={}; margin={}; tracking={}; samples=0; sweeps=0; mismatch=0; first_mismatch=0; sample_mismatch=0
    with zipfile.ZipFile(archive) as zf:
        for name in sorted(zf.namelist()):
            m=NAME.fullmatch(name)
            if not m:raise ValueError(name)
            soil,depth,target=m.groups(); fold=frozen['folds'][soil];axis=fold['axis'];lim=fold['operating_points']['0.02']['limits']['projected']
            with h5py.File(io.BytesIO(zf.read(name))) as f:
                g=f['data']; assert list(g['block0_items'][:])==[b'x-position (cm)',b'y-position (cm)',b'z-position (cm)']; assert g['block1_items'][0]==b'4.77 kHz'
                p=g['block0_values'][:]; z=g['block1_values'][:,0]
            assert len(p)==len(z) and np.isfinite(z).all()
            arc=path_lengths(p);r=responses(z,axis);sweeps+=1;samples+=len(z)
            c,ca=replay(lib,state(lib,axis,lim),z);full=first_alarm(r,lim,BANKS['full'])
            mismatch+=bool(ca.any())!=(full is not None);sample_mismatch+=int(np.count_nonzero(ca!=(r.max(axis=0)>lim)))
            if full is not None and ca.any():first_mismatch+=int(np.flatnonzero(ca)[0]!=full[0])
            if not LABEL.fullmatch(name):continue
            label=group(target); tags=[label]+(['coins/'+depth] if label=='coins' else [])
            margin.setdefault(label,[]).append(float(c.max()/lim))
            for mode,idx in BANKS.items():
                a=first_alarm(r,lim,idx)
                for tag in tags:
                    for root in (counts,by_soil.setdefault(soil,{})):
                        n=root.setdefault(mode,{}).setdefault(tag,[0,0]);n[0]+=a is not None;n[1]+=1
                if a is None or label!='coins':continue
                t,j=a;w=str(WIDTHS[j]); ws=winners.setdefault(mode,{});ws[w]=ws.get(w,0)+1
                ds=winners_by_depth.setdefault(mode,{}).setdefault(depth,{});ds[w]=ds.get(w,0)+1
                step=np.linalg.norm(np.diff(p[t-WIDTHS[j]+1:t+1],axis=0),axis=1)
                tt=tracking.setdefault(mode,{'windows':0,'windows_with_step_gt_5cm':0,'max_step_cm':0.0});tt['windows']+=1;tt['windows_with_step_gt_5cm']+=bool(np.any(step>5));tt['max_step_cm']=max(tt['max_step_cm'],float(step.max()))
                for key,val in center_travel(p,arc,t,j).items():spatial.setdefault(mode,{}).setdefault(key,[]).append(val)
                if full is not None:
                    delta=t-full[0]; assert delta>=0
                    dd=delay.setdefault(mode,{});dd.setdefault('samples',[]).append(delta);dd.setdefault('path_cm',[]).append(float(arc[t]-arc[full[0]]))
    for k in ('empty','coins','other_metal','wood','rock'):assert counts['full'][k]==frozen['pooled']['0.02']['projected'][k]
    return {'archive_sha256':sha,'sweeps':sweeps,'samples':samples,'c_pass_mismatches':mismatch,'c_first_alarm_mismatches':first_mismatch,'c_sample_alarm_mismatches':sample_mismatch,'counts':counts,'by_soil':by_soil,'coin_first_alarm_winner':winners,'coin_first_alarm_winner_by_depth':winners_by_depth,'tracking_quality_diagnostic':tracking,'coin_first_alarm_spatial':{m:{k:stats(v) for k,v in d.items()} for m,d in spatial.items()},'coin_extra_delay_vs_full':{m:{k:stats(v) for k,v in d.items()} for m,d in delay.items()},'peak_threshold_ratio':{k:{'n':len(v),'minimum':float(min(v)),'p05':float(np.quantile(v,.05)),'median':float(np.median(v)),'p95':float(np.quantile(v,.95)),'maximum':float(max(v))} for k,v in margin.items()},'nominal_lab_output_hz':120,'nominal_lab_group_delay_ms':{str(w):(w-1)/2/120*1000 for w in WIDTHS},'fir_mac_per_full_sample':{m:sum((WIDTHS[j]+1)//2 for j in idx) for m,idx in BANKS.items()},'scope':'position used only for evaluation; path length of recorded tracking positions, not target localization or precise elapsed time; 120 Hz approximate laboratory output rate from DOI 10.1109/TGRS.2020.2994814, no verified timestamps or Minelab rate; frozen thresholds; no independent validation'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    with native_workspace() as (d, load):r=run(a.archive,build(d/'ref.so',('-DMIS_EMBEDDED','-ffp-contract=off'), load=load))
    with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:v for k,v in r.items() if k!='by_soil'},indent=2))
    if any(r[k] for k in ('c_pass_mismatches','c_first_alarm_mismatches','c_sample_alarm_mismatches')):raise SystemExit(1)
