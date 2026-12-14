"""Analytical bounds, not a detector or a model of Minelab firmware.
Two equal-width Gaussian envelopes, known centers, independent white noise,
unknown complex amplitudes. No threshold tuning and no device I/O.
"""
import math
import json


def separation(distance_over_sigma):
    """Continuous normalized Gram matrix and per-amplitude noise gain."""
    d = float(distance_over_sigma)
    if not math.isfinite(d) or d < 0:
        raise ValueError('nonnegative finite normalized spacing required')
    if d == 0:
        return {'correlation': 1.0, 'gram_condition': None, 'noise_std_gain': None}
    # expm1 avoids catastrophic cancellation near coincidence.
    x = (d / 2) ** 2 if d < 100 else math.inf
    r = math.exp(-x)
    den = -math.expm1(-x)
    if den == 0:
        return {'correlation': r, 'gram_condition': None, 'noise_std_gain': None}
    return {'correlation': r, 'gram_condition': (1+r)/den,
            'noise_std_gain': 1/math.sqrt(-math.expm1(-2*x))}


def phase_bound(error_over_amplitude):
    """Worst-case angle error for a complex vector within an error disk.
    At radius >= amplitude the disk includes zero: no robust phase guarantee.
    """
    r = float(error_over_amplitude)
    if not math.isfinite(r) or r < 0:
        raise ValueError('nonnegative finite error ratio required')
    return math.degrees(math.asin(r)) if r < 1 else None


def report():
    return {'evidence':'analytic_idealized_not_device_measurement',
            'spacing':[dict(distance_over_sigma=d, **separation(d)) for d in (0,.25,.5,1,1.5,2,3,4)],
            'phase':[dict(error_over_amplitude=r, max_error_deg=phase_bound(r)) for r in (0,.1,.2,.5,.8,1,2)],
            'assumptions':['equal known Gaussian envelopes and centers','continuous normalized templates','independent equal-variance noise','no unknown ground term','phase bound requires a deterministic magnitude bound on residual error']}

if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
