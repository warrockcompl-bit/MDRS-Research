"""Reproduce the v137 external VLF background audit, not an X-Terra test.
Input: pinned public FerroDSP transport-background.npz. No device I/O.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import numpy as np

BLOB_SHA = 'ff4b2942ab44f7291ddd74688f5311165bc061c2'
URL = ('https://raw.githubusercontent.com/neuroandriyanov/FerroDsp/'
       '907ac32dc9f1a54ebd4ebbeb8007841bf90f1b5a/docs/measurements/'
       '2026-11-10_11/data/transport-background.npz')


def wrap(x):
    return (x + 180.) % 360. - 180.


def circular_mean(x):
    v = np.mean(np.exp(1j * np.deg2rad(x)))
    if abs(v) < 1e-12:
        raise ValueError('undefined circular baseline')
    return float(np.rad2deg(np.angle(v)))


def runs(mask):
    edges = np.flatnonzero(np.diff(np.r_[False, mask, False].astype(np.int8)))
    return (edges[1::2] - edges[::2]).tolist()


def audit(data):
    t = np.asarray(data['time_s']); iq = np.asarray(data['iq'])
    n = len(t) if t.ndim == 1 else 0
    if n < 2 or t.dtype.kind != 'f' or iq.shape != (n, 8) or iq.dtype.kind != 'f':
        raise ValueError('expected time vector and N x 8 real floating I/Q')
    dt = np.diff(t)
    if not np.isfinite(t).all() or np.any(dt <= 0):
        raise ValueError('timestamps must be finite and strictly increasing')
    if not np.allclose(dt, .01, rtol=0, atol=1e-8):
        raise ValueError('expected 100 Hz regular timestamp grid; do not bridge missing timestamps')
    v, guard, step = [np.asarray(data[k]) for k in ('valid','timing_guard','phase_step_windows')]
    if any(m.dtype != np.bool_ or m.shape != (n,) for m in (v,guard,step)):
        raise ValueError('boolean masks with one value per timestamp required')
    z = iq[:,0::2] + 1j*iq[:,1::2]
    amp = np.abs(z)
    candidate = v & ~guard & ~step
    ok = candidate & np.isfinite(z).all(axis=1) & np.isfinite(amp).all(axis=1) & (amp > 0).all(axis=1)
    fit = ok & (t < 5); held = ok & (t >= 5)
    if not fit.any() or not held.any():
        raise ValueError('both fixed calibration and held background windows required')
    # No interpolation, no filter across gaps, no fit using held observations.
    phase = np.rad2deg(np.angle(z[ok])); fit_idx = t[ok] < 5
    stats = []
    for k in (0,1,3):
        for kind in ('raw','relative'):
            a = phase[:,k] if kind == 'raw' else wrap(phase[:,k]-phase[:,2])
            base = circular_mean(a[fit_idx]); e = wrap(a[~fit_idx]-base)
            ae = np.sort(np.abs(e))
            stats.append(dict(channel=k, kind=kind, base=base,
                all_std_deg=float(np.std(wrap(a-circular_mean(a)))),
                held_rms_deg=float(np.sqrt(np.mean(e**2))),
                held_p95_abs_deg=float(ae[int(np.ceil(.95*len(ae)))-1]),
                held_max_abs_deg=float(ae[-1]), held_over_001deg=int(np.sum(ae>.01))))
    return dict(cnt=dict(valid=int(v.sum()),timing=int(guard.sum()),step=int(step.sum()),
        eligible=int(ok.sum()),valid_with_timing=int((v&guard).sum()),
        valid_with_step=int((v&step).sum()),nonfinite_eligible=int((candidate&~ok).sum())),
        fit=int(fit.sum()),held=int(held.sum()),dtMin=float(dt.min()),dtMax=float(dt.max()),
        segments=runs(ok),gaps=runs(~ok),reference_amplitude_min=float(amp[ok,2].min()),
        reference_amplitude_max=float(amp[ok,2].max()),stats=stats)


def load_pinned(path):
    raw=Path(path).read_bytes()
    sha=hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
    if sha != BLOB_SHA:
        raise ValueError('not the pinned FerroDSP Git blob')
    # Analyze the exact immutable snapshot used for the Git blob hash.
    with np.load(io.BytesIO(raw), allow_pickle=False) as data:
        if data['labels'].tolist() != ['0I','0Q','1I','1Q','2I','2Q','3I','3Q'] or data['protocol'].item() != 'ferrodsp-am-iq-v1':
            raise ValueError('unexpected label or protocol')
        report=audit(data)
    return dict(sha=sha,bytes=len(raw),**report)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('npz',type=Path)
    args=parser.parse_args()
    print(json.dumps(load_pinned(args.npz),indent=2,allow_nan=False))
