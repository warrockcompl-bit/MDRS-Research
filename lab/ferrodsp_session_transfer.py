"""Cross-session evaluation of frozen v140 TX16 weights, on a new blank recording.
Experimental external VLF complex envelopes; not X-Terra Pro ADC or firmware.
Only the local origin (and separately the comparison fit) uses first 5 seconds.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from ferrodsp_reference_regression import OUTPUTS, fit_reference, residuals, stats

ROOT = Path(__file__).resolve().parent
BLOB_SHA = '2fcef8575d5280d59a2e642f6b5cb208a0547916'
COMMIT = '907ac32dc9f1a54ebd4ebbeb8007841bf90f1b5a'
SOURCE = f'https://github.com/neuroandriyanov/FerroDsp/blob/{COMMIT}/docs/measurements/2026-11-10_11/data/20261111-210151-e0286216.npz'
METHODS = ('raw', 'unit_TX16', 'frozen_v140', 'local_ridge')


def frozen_weights():
    rows = json.loads((ROOT / 'ferrodsp_reference_v140.json').read_text())['features']
    expected = ['RX0_log_amp', 'RX0_phase', 'RX1_log_amp', 'RX1_phase', 'TX17_log_amp', 'TX17_phase']
    if [r['name'] for r in rows] != expected:
        raise ValueError('unexpected v140 feature order')
    return np.asarray([r['weights'] for r in rows], dtype=np.float64).T


def evaluate(data, weights):
    t = np.asarray(data['signals__time_s'])
    iq = np.asarray(data['signals__iq'])
    n = len(t) if t.ndim == 1 else 0
    if n < 17 or t.dtype.kind != 'f' or iq.dtype.kind != 'f' or iq.shape != (n, 8):
        raise ValueError('expected N x 8 floating I/Q and timestamps')
    if not np.isfinite(t).all() or np.any(np.diff(t) <= 0) or t[0] < 0:
        raise ValueError('invalid time axis')
    v, tv, pv = [np.asarray(data['signals__'+k]) for k in ('valid', 'timestamp_valid', 'phase_valid')]
    if any(m.dtype != np.bool_ for m in (v,tv,pv)) or v.shape != (n,) or tv.shape != (n,) or pv.shape != (n,4):
        raise ValueError('invalid quality masks')
    w = np.asarray(weights, dtype=np.float64)
    if w.shape != (2,6) or not np.isfinite(w).all():
        raise ValueError('invalid frozen coefficients')
    ok = v & tv & pv.all(axis=1)
    train, held = iq[ok & (t < 5)], iq[ok & (t >= 5)]
    if len(train) < 16 or len(held) == 0:
        raise ValueError('insufficient calibration or held data')
    # Refit the chart origin, not v140 coefficients. Local ridge is a distinct comparison.
    local = fit_reference(train)
    raw, unit, refit = residuals(held, local)
    _, _, transferred = residuals(held, (local[0], local[1], w))
    metrics = [stats(a) for a in (raw, unit, transferred, refit)]
    dt = np.diff(t[ok])
    return dict(frames=n, eligible=int(ok.sum()), train=len(train), held=len(held),
                gaps=int((dt > .018).sum()), max_gap_s=float(np.max(dt[dt > .018])) if np.any(dt > .018) else None,
                methods=METHODS, scale=local[1].tolist(),
                fit=[dict(feature=k, local_weights=local[2][:,j].tolist(),
                          held=[m[j] for m in metrics]) for j,k in enumerate(OUTPUTS)])


def load_pinned(path):
    raw = Path(path).read_bytes()
    sha = hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()
    if sha != BLOB_SHA:
        raise ValueError('unexpected Git blob')
    # Verify and decode the same immutable bytes, not a reopened path.
    with np.load(io.BytesIO(raw), allow_pickle=False) as data:
        return dict(sha=sha, bytes=len(raw), **evaluate(data, frozen_weights()))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('npz', type=Path)
    print(json.dumps(load_pinned(p.parse_args().npz), indent=2, allow_nan=False))
