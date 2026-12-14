"""Offline, causal calibration qualification using *known* reference signals only.
No hardware access, no production DSP changes. Time is a monotonic clock in seconds.
"""
from dataclasses import dataclass
import math
import numpy as np
from iq_affine_calibration import fit, _xy


@dataclass(frozen=True)
class Limits:
    amplitude_floor: float
    max_phase_deg: float
    max_relative_rms: float
    max_inverse_gain: float
    max_age_s: float
    min_phase_samples: int = 8

    def __post_init__(self):
        values=(self.amplitude_floor,self.max_phase_deg,self.max_relative_rms,
                self.max_inverse_gain,self.max_age_s)
        if not all(math.isfinite(v) and v>0 for v in values) or self.max_phase_deg>180:
            raise ValueError('positive finite limits required; phase <= 180')
        if type(self.min_phase_samples) is not int or self.min_phase_samples<1:
            raise ValueError('positive integer sample minimum required')


def assess(calibration, reference, measured, limits):
    """Held-reference gate: weak corrected outputs never silently disappear."""
    x=_xy(reference); z=calibration.correct(measured)
    if len(x)!=len(z): raise ValueError('paired validation data required')
    ref=x[:,0]+1j*x[:,1]
    a,b=np.abs(ref),np.abs(z)
    if not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError('nonfinite reference or corrected amplitude')
    eligible=a>=limits.amplitude_floor
    usable=eligible & (b>=limits.amplitude_floor)
    # Normalize first, avoiding overflow in the complex cross product.
    angles=np.abs(np.rad2deg(np.angle((z[usable]/b[usable])*np.conj(ref[usable]/a[usable]))))
    scale=float(a.max())
    with np.errstate(over='ignore', invalid='ignore', divide='ignore'):
        relative_rms=float(np.linalg.norm(z/scale-ref/scale)/np.linalg.norm(ref/scale)) if scale>0 else None
    with np.errstate(over='ignore', divide='ignore'):
        inverse_gain=float(1/np.linalg.svd(np.asarray(calibration.matrix),compute_uv=False)[-1])
    maximum=float(angles.max()) if len(angles) else None
    failures=[]
    if eligible.sum()<limits.min_phase_samples: failures.append('insufficient_reference')
    if np.any(eligible & ~usable): failures.append('collapsed_output')
    if maximum is None or not math.isfinite(maximum) or maximum>limits.max_phase_deg: failures.append('phase')
    if relative_rms is None or not math.isfinite(relative_rms) or relative_rms>limits.max_relative_rms: failures.append('relative_rms')
    if not math.isfinite(inverse_gain) or inverse_gain>limits.max_inverse_gain: failures.append('inverse_gain')
    return dict(accepted=not failures, failures=failures, eligible=int(eligible.sum()),
                usable=int(usable.sum()), collapsed=int((eligible & ~usable).sum()),
                max_phase_deg=maximum if maximum is not None and math.isfinite(maximum) else None,
                relative_rms=relative_rms if relative_rms is not None and math.isfinite(relative_rms) else None,
                inverse_gain=inverse_gain if math.isfinite(inverse_gain) else None)


class Session:
    """A rejected refresh invalidates the previous calibration; never extrapolate.

    Caller supplies independent fitting/held acquisitions and completion timestamp.
    Independence and reference labels cannot be authenticated by this software.
    """
    def __init__(self, limits):
        self.limits=limits; self._last=None; self._active=None; self._since=None

    def _advance(self, t):
        if not math.isfinite(t) or (self._last is not None and t<self._last):
            raise ValueError('nondecreasing finite timestamps required')
        self._last=t

    def refresh(self, t, fit_ref, fit_measured, held_ref, held_measured):
        self._advance(t)
        self._active=None; self._since=None
        try:
            cal=fit(fit_ref,fit_measured)
            report=assess(cal,held_ref,held_measured,self.limits)
        except (ValueError, np.linalg.LinAlgError, FloatingPointError, OverflowError):
            return dict(accepted=False, failures=['invalid_calibration'])
        if report['accepted']:
            self._active=cal; self._since=t
        return report

    def correct(self,t,measured):
        self._advance(t)
        if self._active is None or t-self._since>self.limits.max_age_s:
            self._active=None; self._since=None
            return None
        try:
            return self._active.correct(measured)
        except (ValueError, np.linalg.LinAlgError, FloatingPointError, OverflowError):
            self._active=None; self._since=None
            return None
