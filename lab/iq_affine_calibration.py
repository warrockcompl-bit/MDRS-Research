"""Offline calibration of a static affine I/Q receiver using known complex references.
No device I/O. Unknown ground/target signals are not valid reference labels.
"""
from dataclasses import dataclass
import numpy as np


def _xy(z):
    z = np.asarray(z, dtype=np.complex128)
    if z.ndim != 1 or not len(z) or not np.isfinite(z).all():
        raise ValueError('finite nonempty complex vector required')
    return np.column_stack((z.real, z.imag))

@dataclass(frozen=True)
class Calibration:
    matrix: tuple
    offset: tuple
    reference_condition: float
    receiver_condition: float
    fit_rms: float

    def correct(self, measured):
        y = _xy(measured)
        x = np.linalg.solve(np.asarray(self.matrix).T, (y-self.offset).T).T
        if not np.isfinite(x).all():
            raise ValueError('nonfinite corrected values')
        return x[:,0]+1j*x[:,1]


def fit(reference, measured, *, max_condition=100.):
    """Least squares y = x @ M + b; reject unidentifiable/ill-conditioned fit."""
    x, y = _xy(reference), _xy(measured)
    if x.shape != y.shape or len(x)<4 or not np.isfinite(max_condition) or max_condition<=1:
        raise ValueError('four or more paired references and valid condition ceiling required')
    xc = x-x.mean(axis=0)
    yc = y-y.mean(axis=0)
    m, _, rank, sv = np.linalg.lstsq(xc, yc, rcond=None)
    rc = float(sv[0]/sv[-1]) if rank==2 else float('inf')
    mc = float(np.linalg.cond(m))
    if rank!=2 or not np.isfinite([rc,mc]).all() or max(rc,mc)>max_condition:
        raise ValueError('unidentifiable or ill-conditioned calibration')
    b=y.mean(axis=0)-x.mean(axis=0)@m
    rms=float(np.sqrt(np.mean(np.sum((x@m+b-y)**2,axis=1))))
    if not np.isfinite([*m.ravel(),*b,rms]).all():
        raise ValueError('nonfinite calibration')
    return Calibration(tuple(map(tuple,m)),tuple(b),rc,mc,rms)


def validate(calibration, reference, measured, *, min_amplitude):
    """Report errors on separately acquired labeled validation data. No auto-pass."""
    x=_xy(reference); z=calibration.correct(measured)
    if len(x)!=len(z) or not np.isfinite(min_amplitude) or min_amplitude<=0:
        raise ValueError('paired validation data and positive amplitude floor required')
    ref=x[:,0]+1j*x[:,1]; valid=(np.abs(ref)>=min_amplitude)&(np.abs(z)>=min_amplitude)
    phase=np.abs(np.rad2deg(np.angle(z[valid]*np.conj(ref[valid]))))
    return dict(samples=len(z),phase_samples=int(valid.sum()),excluded_phase=int((~valid).sum()),
                rms=float(np.sqrt(np.mean(np.abs(z-ref)**2))),
                max_phase_deg=float(phase.max()) if len(phase) else None,
                rms_phase_deg=float(np.sqrt(np.mean(phase**2))) if len(phase) else None)
