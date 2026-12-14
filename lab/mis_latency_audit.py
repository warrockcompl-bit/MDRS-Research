"""Exploratory causal filter alternatives; frozen source-soil split, no deployment."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from scipy.signal import minimum_phase, sosfilt
from mis_sample_benchmark import KERNELS, load, project, group, SOILS, DEPTHS, threshold
from mis_prefix_audit import envelope, hit, summarize

ROOT=Path(__file__).resolve().parent
FFT=262144

def minphase(k):
    # Restore the two affine nuisance nulls after approximate spectral factorization.
    h=minimum_phase(k, half=False, n_fft=FFT)
    t=np.arange(len(h),dtype=float); t-=t.mean()
    h-=h.mean(); h-=t*(h@t)/(t@t)
    return h/np.linalg.norm(h)

def pole(k):
    # Match the peak frequency of the symmetric original. Four repeated poles,
    # two zeros at DC. No data or labels used for this design.
    w=2*np.pi*np.argmax(abs(np.fft.rfft(k,FFT)))/FFT
    s=np.sin(w/2); return float((np.sqrt(1+s*s)-s)**2)

def smooth_second_difference(x,a):
    # Two differences explicitly reject affine input; reset at each sweep.
    # No reflection, padding with future samples or filtfilt.
    d=np.zeros(len(x)); d[2:]=np.diff(x,n=2)
    sos=np.array([[1.,0.,0.,1.,-2*a,a*a],[1.,0.,0.,1.,-2*a,a*a]])
    return sosfilt(sos,d)*(1-a)**4

def recursive(x,poles,warmup_fraction):
    out=np.zeros(len(x))
    for k,a in zip(KERNELS,poles):
        r=np.abs(smooth_second_difference(x,a)); r[:int(np.ceil(len(k)*warmup_fraction))-1]=0
        np.maximum(out,r,out=out)
    return out

def diagnostics(k,h,a):
    t=np.arange(len(k)); mag=abs(np.fft.rfft(k,FFT)); mh=abs(np.fft.rfft(h,FFT));
    return {'width':len(k),'original_energy_centroid':float(t@(k*k)),
            'asymmetric_energy_centroid':float(t@(h*h)), 'relative_max_magnitude_error':float(max(abs(mag-mh))/max(mag)),
            'dc_residual':float(h.sum()),'ramp_residual':float(t@h),'iir_pole':a}

def run(archive):
    with archive.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    frozen=json.loads((ROOT/'mis_sample_v092.json').read_text())
    if sha!=frozen['archive_sha256']:raise ValueError('archive mismatch')
    hs=tuple(minphase(k) for k in KERNELS); ps=tuple(pole(k) for k in KERNELS)
    # All methods and warmups chosen before evaluation; no posthoc adjustment.
    methods={'full':lambda x:envelope(x,KERNELS),'asymmetric':lambda x:envelope(x,hs),
             'iir_full_warmup':lambda x:recursive(x,ps,1.),'iir_half_warmup':lambda x:recursive(x,ps,.5)}
    rows=load(archive); pooled={}; paired={}; delays={}; folds={}
    for held in SOILS:
        axis=frozen['folds'][held]['axis']; limit=frozen['folds'][held]['operating_points']['0.02']['limits']['projected']
        cal=[]
        for s in SOILS:
            if s!=held:
                for d in DEPTHS:cal.extend([z for so,de,t,z in rows if (so,de,t)==(s,d,'Empty')][1::2])
        limits={n:threshold([float(fn(project(z,axis)).max()) for z in cal],.02) for n,fn in methods.items()}
        if not np.isclose(limits['full'],limit,rtol=1e-12,atol=0):raise ValueError('frozen limit mismatch')
        limits['full']=limit; counts={};folds[held]={'thresholds':limits,'calibration':len(cal),'counts':counts}
        for s,d,t,z in rows:
            if s!=held:continue
            x=project(z,axis); a={n:hit(fn(x),limits[n]) for n,fn in methods.items()}; ref=a['full']; label=group(t)
            for n,idx in a.items():
                for tag in [label]+(['coins/'+d] if label=='coins' else []):
                    for root in (counts,pooled):
                        v=root.setdefault(n,{}).setdefault(tag,[0,0]);v[0]+=idx is not None;v[1]+=1
                    if n=='full':continue
                    p=paired.setdefault(n,{}).setdefault(tag,dict(gained=0,lost=0,both=0,neither=0))
                    p['both' if idx is not None and ref is not None else 'gained' if idx is not None else 'lost' if ref is not None else 'neither']+=1
                    if idx is not None and ref is not None:delays.setdefault(n,{}).setdefault(tag,[]).append(idx-ref)
    for label in ('coins','empty','other_metal','wood','rock'):
        if pooled['full'][label]!=frozen['pooled']['0.02']['projected'][label]:raise ValueError('frozen counts mismatch')
    return dict(archive_sha256=sha,sweeps=len(rows),filter_design=[diagnostics(k,h,a) for k,h,a in zip(KERNELS,hs,ps)],folds=folds,pooled=pooled,paired=paired,first_alarm_delta_samples={n:{t:{**summarize(v),'earlier':sum(i<0 for i in v),'later':sum(i>0 for i in v),'equal':sum(i==0 for i in v)} for t,v in ts.items()} for n,ts in delays.items()},scope='Reused data, source-only calibration, first threshold crossing anywhere, no localization or native hardware; no production changes.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=run(a.archive)
    with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:r[k] for k in ('filter_design','pooled','first_alarm_delta_samples')},indent=2))
