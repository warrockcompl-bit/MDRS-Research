"""Read-only audit of measured MPT spectra (Zenodo 8139157).
No time-domain reconstruction, firmware access, or code execution from input ZIP.
Dependencies: numpy, scipy, openpyxl. Input is the published data.zip.
"""
import argparse
import hashlib
import io
import itertools
import json
from pathlib import Path
import zipfile

import numpy as np
from openpyxl import load_workbook
from scipy.io import loadmat

FREQ = np.array([5000., 8000., 10000., 15000.])
MD5 = 'cb816d5c40b753f29eaa9ff1ff499716'
REPEAT = {
    'One_Penny': ('Coins/Measurement_Data/one_p_10_repeats/matlab.mat', 'OnePence2017'),
    'One_Pound': ('Coins/Measurement_Data/one_pound_10_repeats/data.mat', 'OnePound2017'),
}


def trace_at(f, eig, target=FREQ, log_grid=True):
    """Sum unordered eigenvalues, then interpolate complex trace in log Hz."""
    f, eig, target = map(np.asarray, (f, eig, target))
    if f.ndim != 1 or len(f) < 2 or eig.shape[:2] != (len(f), 3):
        raise ValueError('expected frequency x 3 [x repeat]')
    if (not np.all(np.isfinite(f)) or not np.all(np.isfinite(eig)) or
            not np.all(np.isfinite(target)) or np.any(f <= 0) or np.any(np.diff(f) <= 0)
            or np.any(target < f[0]) or np.any(target > f[-1])):
        raise ValueError('invalid grid or extrapolation')
    tr = eig.sum(axis=1)
    flat = tr.reshape(len(f), -1)
    x = np.log(f) if log_grid else f
    y = np.log(target) if log_grid else target
    out = np.stack([np.interp(y, x, a.real)+1j*np.interp(y, x, a.imag)
                    for a in flat.T], axis=1)
    return out.reshape((len(target),)+tr.shape[1:])


def phase_gap(a, b):
    """Shortest circular phase distance in degrees, undefined at zero."""
    a, b = np.asarray(a), np.asarray(b)
    if np.any(abs(a) == 0) or np.any(abs(b) == 0):
        raise ValueError('zero trace has no phase')
    return np.abs(np.rad2deg(np.angle(a*np.conj(b))))


def read_workbook(z, path):
    with io.BytesIO(z.read(path)) as buf:
        w = load_workbook(buf, read_only=True, data_only=True)
        try:
            rows = list(w.active.values)
        finally:
            w.close()
    header = rows[0][:4]
    known_key11 = path.endswith('/key11.xlsx') and header == ('Frequency','Eigenvalue 1','Eigenvalue','Eigenvalue 2')
    if header != ('Frequency','Eigenvalue 1','Eigenvalue 2','Eigenvalue 3') and not known_key11:
        raise ValueError(f'Unexpected header: {path}')
    data = [r[:4] for r in rows[1:] if isinstance(r[0], (int,float))]
    f = np.array([r[0] for r in data], float)
    eig = np.array([[complex(str(v).replace('i','j')) for v in r[1:]] for r in data])
    return f, eig


def read_repeats(z, path, prefix, expected_f):
    mat = loadmat(io.BytesIO(z.read(path)))
    arrays = [mat[f'{prefix}eigenvalue{i}{suffix}'] for i in (1,2,3) for suffix in ('','Imag')]
    # MAT frequency column is 0.11925..95.4, exactly 1/1000 of the XLSX Hz grid.
    for a in arrays:
        if a.shape != (len(expected_f),11) or not np.allclose(a[:,0]*1000,expected_f,rtol=1e-9,atol=1e-8):
            raise ValueError('repeat grid mismatch')
    return np.stack([arrays[i][:,1:]+1j*arrays[i+1][:,1:] for i in (0,2,4)],axis=1)


def pair_summary(names, tr, tolerance=2.):
    # Descriptive pair geometry, not a classification test. Only coin/coin and coin/key pairs.
    pairs = [(names[i],names[j],phase_gap(tr[i],tr[j])) for i,j in itertools.combinations(range(len(names)),2)
             if not (names[i].startswith('key') and names[j].startswith('key'))]
    def describe(cols):
        distances = [(a,b,float(np.max(d[cols]))) for a,b,d in pairs]
        return {'pairs_within_2deg':sum(d<=tolerance for _,_,d in distances),
                'closest_pair':list(min(distances,key=lambda x:x[2]))}
    return {'pair_count':len(pairs),'single':{str(int(f)):describe([i]) for i,f in enumerate(FREQ)},
            'park_field_joint':describe([0,2,3]),'all_four_joint':describe([0,1,2,3])}


def repeat_summary(tr):
    # All ten repeats: dispersion around complex mean, no independent test/class labels claimed.
    mean = tr.mean(axis=1)
    gap = phase_gap(tr,mean[:,None])
    return {'phase_mean_deg':np.rad2deg(np.angle(mean)).tolist(),
            'phase_p90_abs_dev_deg':np.quantile(gap,.9,axis=1).tolist(),
            'phase_max_abs_dev_deg':np.max(gap,axis=1).tolist(),
            'amplitude_cv':(np.std(abs(tr),axis=1,ddof=1)/np.mean(abs(tr),axis=1)).tolist()}


def audit(path):
    with open(path,'rb') as f:
        md5=hashlib.file_digest(f,'md5').hexdigest()
    if md5 != MD5:
        raise ValueError('published archive MD5 mismatch')
    with zipfile.ZipFile(path) as z:
        paths=sorted(n for n in z.namelist() if n.endswith('.xlsx') and n.count('/')==2 and '/Measurement_Data/' in n)
        data={Path(n).stem:read_workbook(z,n) for n in paths}
        if len(data)!=16 or any(len(f)!=28 for f,_ in data.values()):
            raise ValueError('unexpected measurement inventory')
        names=list(data)
        spectra=np.stack([trace_at(*data[n]) for n in names])
        repeats={n:repeat_summary(trace_at(data[n][0],read_repeats(z,p,prefix,data[n][0]))) for n,(p,prefix) in REPEAT.items()}
        # Interpolation sensitivity to using linear Hz, rather than log Hz.
        delta=np.stack([phase_gap(trace_at(f,e), trace_at(f,e,log_grid=False)) for f,e in data.values()])
        return {'source':'https://doi.org/10.5281/zenodo.8139157','archive_md5':md5,'archive_entries':len(z.namelist()),
                'frequency_hz':FREQ.tolist(),'objects':names,'measured_frequency_points':448,
                'trace_phase_deg':dict(zip(names,np.rad2deg(np.angle(spectra)).tolist())),
                'pair_geometry':pair_summary(names,spectra),'repeat_dispersion':repeats,
                'interpolation_max_phase_difference_deg':np.max(delta,axis=0).tolist(),
                'limitations':['tensor eigenvalues, not coil I/Q','interpolated frequencies, not direct measurements','trace discards directional information','descriptive pair counts, not accuracy','2-degree tolerance illustrative, not device noise','no ground, depth, temporal signal or firmware validation']}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.archive.resolve()==args.output.resolve():
        p.error('output must not overwrite source')
    result=audit(args.archive)
    with args.output.open('x',encoding='utf-8') as f:
        json.dump(result,f,indent=2,allow_nan=False); f.write('\n')


if __name__=='__main__':
    main()
