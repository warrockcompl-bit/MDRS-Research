"""Exploratory single-channel MIS2019 benchmark without positions or timestamps."""
import argparse
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path
import h5py
import numpy as np
from mis_coin_benchmark import SOILS, DEPTHS, threshold

LABEL = re.compile(r'\d+_(Coop|Rocky|UnCoop)_(Flush|5cm|10cm)_(Empty|10Cent|1Euro|WoodM|WoodS|Rock1|Rock2|RingPull|BallBearing)\.h5')
MODES = ('raw_bank', 'projected', 'adaptive')
HISTORY = 128

def kernel(sigma):
    t = np.arange(-3*sigma, 3*sigma+1, dtype=float)
    k = np.exp(-.5*(t/sigma)**2)
    k -= k.mean()
    return k/np.linalg.norm(k)

KERNELS = tuple(kernel(s) for s in (8,16,32))

def load(path):
    rows = []
    with zipfile.ZipFile(path) as a:
        for name in sorted(a.namelist()):
            m = LABEL.fullmatch(name)
            if not m: continue
            with h5py.File(io.BytesIO(a.read(name))) as f:
                g = f['data']
                if g['block1_items'][0] != b'4.77 kHz': raise ValueError('wrong frequency')
                z = g['block1_values'][:,0]
            if z.ndim != 1 or len(z)<193 or not np.isfinite(z).all(): raise ValueError('invalid signal')
            rows.append((*m.groups(),z))
    if not rows: raise ValueError('no data')
    return rows

def fit_axis(blanks):
    cov = np.zeros((2,2))
    for z in blanks:
        d = z[20:]-z[:-20]
        a = np.column_stack((d.real,d.imag))
        cov += a.T@a/len(a)
    if not blanks or not np.any(cov): raise ValueError('no calibration variation')
    return np.linalg.eigh(cov)[1][:,0]

def project(z,axis):
    return z.real*axis[0]+z.imag*axis[1]

def fit_floors(blanks,axis):
    # Equal weight by sweep; fixed training-only scale, no target labels.
    return np.array([max(np.median([np.sqrt(np.mean(np.convolve(project(z,axis),k,'valid')**2)) for z in blanks]),1e-12) for k in KERNELS])

def adaptive_response(r, width, floor):
    # r[i] is available at sample i+width-1. History uses disjoint earlier
    # FIR windows, not any sample of the current window or its future.
    r = np.abs(np.asarray(r,dtype=float))
    if width<1 or not np.isfinite(floor) or floor<=0: raise ValueError('invalid scale')
    idx=np.arange(len(r)); stop=np.maximum(0,idx-width+1); start=np.maximum(0,stop-HISTORY)
    ss=np.r_[0.,np.cumsum(r*r)]
    n=stop-start
    rms=np.sqrt(np.maximum(0,(ss[stop]-ss[start])/np.maximum(n,1)))
    # During startup use fixed floor until full history exists. Never amplify.
    gain=np.where(n>=HISTORY,np.maximum(1.,rms/floor),1.)
    return r/gain

def score(z,axis,floors):
    q=project(z,axis)
    raw=[]; proj=[]; adaptive=[]
    for k,floor in zip(KERNELS,floors):
        raw.append(np.abs(np.convolve(z,k,'valid')).max())
        r=np.convolve(q,k,'valid')
        proj.append(np.abs(r).max())
        adaptive.append(adaptive_response(r,len(k),floor).max())
    return dict(zip(MODES,map(float,(max(raw),max(proj),max(adaptive)))))

def group(t):
    if t=='Empty':return 'empty'
    if t in ('10Cent','1Euro'):return 'coins'
    if t in ('WoodM','WoodS'):return 'wood'
    if t in ('Rock1','Rock2'):return 'rock'
    return 'other_metal'

GROUPS=('empty','coins','wood','rock','other_metal',*DEPTHS)

def evaluate(rows):
    folds={}
    for held in SOILS:
        fit=[];cal=[]
        for s in SOILS:
            if s==held:continue
            for d in DEPTHS:
                g=[z for soil,dep,t,z in rows if soil==s and dep==d and t=='Empty']
                fit.extend(g[::2]);cal.extend(g[1::2])
        axis=fit_axis(fit); floors=fit_floors(fit,axis)
        cs=[score(z,axis,floors) for z in cal]
        out={}
        for alpha in (.05,.02):
            lim={m:threshold([x[m] for x in cs],alpha) for m in MODES}
            out[str(alpha)]={'limits':lim,'metrics':{m:{g:[0,0] for g in GROUPS} for m in MODES}}
        for s,d,t,z in rows:
            if s!=held:continue
            v=score(z,axis,floors); g=group(t)
            for a in out.values():
                for m in MODES:
                    for key in ((g,d) if g=='coins' else (g,)):
                        a['metrics'][m][key][0]+=int(v[m]>a['limits'][m]);a['metrics'][m][key][1]+=1
        folds[held]={'fit':len(fit),'calibration':len(cal),'axis':axis.tolist(),'floors':floors.tolist(),'operating_points':out}
    pooled={str(a):{m:{g:np.sum([v['operating_points'][str(a)]['metrics'][m][g] for v in folds.values()],axis=0).tolist() for g in GROUPS} for m in MODES} for a in (.05,.02)}
    return {'selected':len(rows),'frequency_khz':4.77,'sample_kernel_lengths':[len(k) for k in KERNELS],'history_samples':HISTORY,'folds':folds,'pooled':pooled}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    with a.archive.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    r=evaluate(load(a.archive));r['archive_sha256']=sha
    with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
if __name__=='__main__':main()
