"""Measured MIS2019 coin/empty sweep benchmark, no device access.
Only 4.77 kHz, no object localization or other target categories.
"""
import argparse
import hashlib
import io
import json
import math
import re
import zipfile
from pathlib import Path
import h5py
import numpy as np

STEP = .5  # cm of cumulative x travel, not time or net position
MODES = ('contrast', 'detrended', 'projected')
SOILS = ('Coop', 'Rocky', 'UnCoop')
DEPTHS = ('Flush', '5cm', '10cm')
LABEL = re.compile(r'\d+_(Coop|Rocky|UnCoop)_(Flush|5cm|10cm)_(Empty|10Cent|1Euro)\.h5')


def resample(p, z):
    if p.ndim != 2 or p.shape[1] != 3 or z.shape != (len(p),) or not np.isfinite(p).all() or not np.isfinite(z).all():
        raise ValueError('invalid sweep')
    d = np.r_[0., np.cumsum(np.abs(np.diff(p[:, 0])))]
    d, idx = np.unique(d, return_index=True)
    grid = np.arange(0, d[-1], STEP)
    if len(grid) < 65:
        raise ValueError('short sweep')
    return np.interp(grid, d, z[idx].real) + 1j*np.interp(grid, d, z[idx].imag)


def load(path):
    sweeps = []
    with zipfile.ZipFile(path) as arc:
        for name in sorted(arc.namelist()):
            match = LABEL.fullmatch(name)
            if not match:
                continue
            with h5py.File(io.BytesIO(arc.read(name))) as f:
                g = f['data']
                if list(g['block0_items'][:]) != [b'x-position (cm)', b'y-position (cm)', b'z-position (cm)'] or list(g['block1_items'][:])[0] != b'4.77 kHz':
                    raise ValueError('unexpected schema')
                p = g['block0_values'][:]
                z = g['block1_values'][:, 0]
            sweeps.append((*match.groups(), resample(p,z)))
    if not sweeps:
        raise ValueError('no sweeps')
    return sweeps


def kernel(sigma):
    half = int(3*sigma/STEP)
    t = np.arange(-half, half+1)*STEP
    k = np.exp(-.5*(t/sigma)**2)
    k -= k.mean() # symmetric zero DC and zero linear response
    return k/np.linalg.norm(k)


KERNELS = tuple(kernel(s) for s in (2.,4.,8.))
# Baseline: difference of two adjacent 5 cm averages, normalized energy.
BASE = np.r_[np.ones(10),-np.ones(10)]/np.sqrt(20)


def nuisance_axis(blanks):
    # Every calibration sweep has equal weight. Direction from local variations,
    # not absolute electronic offsets. No target or held-out soil samples.
    cov = np.zeros((2,2))
    for z in blanks:
        d = z[10:] - z[:-10]
        a = np.column_stack((d.real,d.imag))
        cov += a.T@a/len(a)
    if not blanks or not np.any(cov):
        raise ValueError('no calibration variation')
    return np.linalg.eigh(cov)[1][:,0]


def score(z, axis):
    contrast = np.abs(np.convolve(z, BASE, 'valid')).max()
    # All modes operate over complete valid windows, never zero-padding edges.
    q = axis[0]*z.real + axis[1]*z.imag
    return {'contrast':float(contrast),
            'detrended':float(max(np.abs(np.convolve(z,k,'valid')).max() for k in KERNELS)),
            'projected':float(max(np.abs(np.convolve(q,k,'valid')).max() for k in KERNELS))}


def threshold(values, alpha=.05):
    # Rank-based conservative empirical limit; not a guarantee under soil shift.
    vals = sorted(values)
    k = math.ceil((len(vals)+1)*(1-alpha))
    if k > len(vals):
        raise ValueError('too few calibration blanks')
    return float(vals[k-1])


def evaluate(sweeps):
    folds = {}
    for held in SOILS:
        # Separate model fit and threshold calibration by whole sweep, stratified
        # by source soil and depth. Never use held-out samples for either.
        fit, calib = [], []
        for soil in SOILS:
            if soil==held: continue
            for depth in DEPTHS:
                group = [z for s,d,t,z in sweeps if s==soil and d==depth and t=='Empty']
                fit.extend(group[::2]); calib.extend(group[1::2])
        axis = nuisance_axis(fit)
        cs = [score(z,axis) for z in calib]
        limits = {m:threshold([x[m] for x in cs]) for m in MODES}
        metrics = {m:{'empty':[0,0], 'coins':[0,0], **{d:[0,0] for d in DEPTHS}} for m in MODES}
        for s,d,t,z in sweeps:
            if s!=held: continue
            v = score(z,axis)
            for m in MODES:
                for group in (('empty',) if t=='Empty' else ('coins',d)):
                    metrics[m][group][0] += int(v[m]>limits[m]); metrics[m][group][1] += 1
        folds[held] = dict(fit=len(fit),calibration=len(calib),axis=axis.tolist(),limits=limits,metrics=metrics)
    pooled = {m:{g:np.sum([v['metrics'][m][g] for v in folds.values()],axis=0).tolist() for g in ('empty','coins',*DEPTHS)} for m in MODES}
    return dict(frequency_khz=4.77, step_cm=STEP, folds=folds, pooled=pooled, selected=len(sweeps))


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('archive',type=Path); p.add_argument('--output',type=Path,required=True); a=p.parse_args()
    with a.archive.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    r=evaluate(load(a.archive)); r['archive_sha256']=sha
    with a.output.open('x') as f: json.dump(r,f,indent=2,allow_nan=False); f.write('\n')

if __name__=='__main__': main()
