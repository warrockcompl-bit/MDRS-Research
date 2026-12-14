"""Conditional phase bounds for measured MPT eigenvalue spectra (not coil data).
Real and imaginary eigenvalues treated independently: no common eigenbasis assumed.
"""
import argparse, hashlib, itertools, json, zipfile
from pathlib import Path
import numpy as np
from mpt_spectral_audit import MD5, FREQ, read_workbook
from specimen_generalization import circular_delta


def interval(e):
    """Circular center/halfwidth (deg) of conservative Rayleigh rectangle.
    Ideal unit real vector u, response u.T M u. No claim for general Tx/Rx.
    """
    e=np.asarray(e)
    if e.shape != (3,) or not np.isfinite(e).all():
        raise ValueError('expected three finite entries')
    x,y=e.real,e.imag
    if x.min()<=0<=x.max() and y.min()<=0<=y.max():
        return 0.,180. # origin potentially reachable; phase undefined
    a=np.sort(np.mod(np.degrees(np.angle(np.array([i+1j*j for i in (x.min(),x.max()) for j in (y.min(),y.max())]))),360))
    gaps=np.diff(np.r_[a,a[0]+360]); k=int(np.argmax(gaps)); width=360-gaps[k]
    return float((a[(k+1)%4]+width/2)%360),float(width/2)


def interpolate(f,e):
    # Illustrative interpolation of sorted eigenvalues of each real matrix separately.
    f,e=np.asarray(f),np.asarray(e)
    if f.ndim!=1 or e.shape!=(len(f),3) or not np.isfinite(f).all() or not np.isfinite(e).all() or np.any(f<=0) or np.any(np.diff(f)<=0) or FREQ[0]<f[0] or FREQ[-1]>f[-1]:
        raise ValueError('invalid spectrum')
    def part(a):
        return np.stack([np.interp(np.log(FREQ),np.log(f),v) for v in np.sort(a,axis=1).T],axis=1)
    return part(e.real)+1j*part(e.imag)


def evaluate(spectra):
    names=list(spectra); e=np.stack(list(spectra.values()))
    t=e.sum(axis=2)
    if np.any(abs(t)==0):raise ValueError('undefined trace phase')
    phase=np.degrees(np.angle(t)); bounds=np.array([[interval(v) for v in row] for row in e]); center,half=bounds[:,:,0],bounds[:,:,1]
    pairs=[(i,j) for i,j in itertools.combinations(range(len(names)),2) if not(names[i].startswith('key') and names[j].startswith('key'))]
    modes={'5k':[0],'15k':[3],'5_15':[0,3],'all_four':[0,1,2,3]}
    rows={}
    for label,cols in modes.items():
        g=np.array([circular_delta(phase[i,cols],phase[j,cols]) for i,j in pairs]);
        r=np.array([circular_delta(center[i,cols],center[j,cols])-half[i,cols]-half[j,cols] for i,j in pairs]);
        rows[label]={'trace_overlap':{str(x):int(np.sum(np.all(g<=2*x,axis=1))) for x in (0,1,2,5)},'orientation_outer_overlap':{str(x):int(np.sum(np.all(r<=2*x,axis=1))) for x in (0,1,2,5)}}
    # Difference phase cancels a common additive phase shift. Independent per-channel
    # errors +/- e per object give +/- 2e per difference, hence pair overlap at 4e.
    relative=phase[:,3]-phase[:,0]; gaps=np.array([circular_delta(relative[i],relative[j]) for i,j in pairs]);
    return dict(objects=names,pairs=len(pairs),phase_deg=dict(zip(names,phase.tolist())),orientation_width_deg=dict(zip(names,(2*half).tolist())),modes=rows,relative_5_15={'overlap':{str(x):int(np.sum(gaps<=4*x)) for x in (0,1,2,5)},'closest_gap_deg':float(gaps.min())})


def audit(path):
    with open(path,'rb') as f: md5=hashlib.file_digest(f,'md5').hexdigest()
    if md5!=MD5:raise ValueError('archive hash mismatch')
    with zipfile.ZipFile(path) as z:
        paths=sorted(n for n in z.namelist() if n.endswith('.xlsx') and n.count('/')==2 and '/Measurement_Data/' in n)
        s={Path(p).stem:interpolate(*read_workbook(z,p)) for p in paths}
    if len(s)!=16:raise ValueError('unexpected inventory')
    return dict(md5=md5,frequency_hz=FREQ.tolist(),**evaluate(s))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    result=audit(a.archive)
    with a.output.open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
