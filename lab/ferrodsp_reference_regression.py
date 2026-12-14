"""Frozen TX-reference regression on external VLF complex envelopes (research only).

Fit exclusively on the first five seconds; never adapt from held samples.
No target-free TX guarantee: a target coupled to the witness is subtracted too.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from ferrodsp_background_audit import BLOB_SHA, audit as validate_background

OUTPUTS = (0, 1, 2, 3, 6, 7)
WITNESS = (4, 5)  # TX16 log amplitude and phase (radians)
RIDGE = .1


def wrap_rad(x):
    return (x + np.pi) % (2 * np.pi) - np.pi


def features(iq):
    a = np.asarray(iq, dtype=np.float64)
    if a.ndim != 2 or a.shape[1] != 8 or not np.isfinite(a).all():
        raise ValueError('expected finite N x 8 I/Q')
    z = a[:, ::2] + 1j * a[:, 1::2]
    amplitude = np.abs(z)
    if not np.isfinite(amplitude).all() or np.any(amplitude <= 0):
        raise ValueError('invalid amplitude')
    result = np.empty_like(a)
    result[:, ::2] = np.log(amplitude)
    result[:, 1::2] = np.angle(z)
    return result


def center(x, origin):
    y = x - origin
    y[:, 1::2] = wrap_rad(y[:, 1::2])
    return y


def fit_reference(train_iq):
    x = features(train_iq)
    if len(x) < 16:
        raise ValueError('insufficient training data')
    local = center(x, x[0])
    # A single local chart is appropriate only for a stable background.
    if np.any(np.ptp(local[:, 1::2], axis=0) >= np.pi):
        raise ValueError('ambiguous calibration phase chart')
    origin = x[0] + local.mean(axis=0)
    f = center(x, origin)
    witness = f[:, WITNESS]
    scale = np.sqrt(np.mean(witness**2, axis=0))
    if not np.isfinite(scale).all() or np.any(scale <= 1e-12):
        raise ValueError('unresolved reference variation')
    normalized = witness / scale
    gram = normalized.T @ normalized / len(f)
    cross = normalized.T @ f[:, OUTPUTS] / len(f)
    # Standardize both witness coordinates before regularization; units matter.
    weights = np.linalg.solve(gram + RIDGE * np.eye(2), cross) / scale[:, None]
    if not np.isfinite(weights).all():
        raise ValueError('nonfinite reference regression')
    return origin, scale, weights


def residuals(iq, model):
    origin, _, weights = model
    f = center(features(iq), origin)
    raw = f[:, OUTPUTS]
    witness = f[:, WITNESS]
    unit = raw - witness[:, np.array(OUTPUTS) % 2]
    reg = raw - witness @ weights
    if not np.isfinite(reg).all():
        raise ValueError('nonfinite residual')
    return raw, unit, reg


def leakage_bound(weights, witness_target_norm):
    """Max absolute subtraction per output, in log-amplitude/radian units.

    Requires independently bounded target contribution to TX log/phase.
    Cauchy-Schwarz: |w.T d| <= ||w||_2 ||d||_2. Not a field estimate.
    """
    w = np.asarray(weights, dtype=float)
    if (w.shape != (2, 6) or not np.isfinite(w).all()
            or not np.isfinite(witness_target_norm) or witness_target_norm < 0):
        raise ValueError('invalid leakage bound input')
    b = np.hypot(w[0], w[1]) * witness_target_norm
    if not np.isfinite(b).all():
        raise ValueError('unrepresentable leakage bound')
    return b


def stats(resid):
    # Log-amplitude *100 is log-percent, not exact percent change.
    a = np.abs(resid) * np.array([100., 180 / np.pi] * 3)
    return [dict(rms=float(np.sqrt(np.mean(col**2))),
                 p95=float(np.sort(col)[int(np.ceil(.95 * len(col))) - 1]),
                 max=float(np.max(col))) for col in a.T]


def audit(data):
    validate_background(data)  # existing shape/time/mask and nonempty fit/held checks
    t, iq = np.asarray(data['time_s']), np.asarray(data['iq'])
    valid = data['valid'] & ~data['timing_guard'] & ~data['phase_step_windows']
    amp = np.hypot(iq[:, ::2], iq[:, 1::2])
    valid &= np.isfinite(iq).all(axis=1) & np.isfinite(amp).all(axis=1) & (amp > 0).all(axis=1)
    train, held = iq[valid & (t < 5)], iq[valid & (t >= 5)]
    model = fit_reference(train)
    a, b = [list(map(stats, residuals(q, model))) for q in (train, held)]
    rows = [dict(feature=k, w=model[2][:, i].tolist(),
                 calibration=[v[i] for v in a], held=[v[i] for v in b])
            for i, k in enumerate(OUTPUTS)]
    return dict(train=len(train), held=len(held), scale=model[1].tolist(),
                lambda_=RIDGE, fit=rows)


def load_pinned(path):
    raw = Path(path).read_bytes()
    sha = hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()
    if sha != BLOB_SHA:
        raise ValueError('unexpected Git blob')
    # Analyze the exact immutable snapshot used for the Git blob hash.
    with np.load(io.BytesIO(raw), allow_pickle=False) as data:
        return dict(sha=sha, **audit(data))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('npz', type=Path)
    print(json.dumps(load_pinned(p.parse_args().npz), indent=2, allow_nan=False))
