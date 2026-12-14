"""Joint gain/phase robustness bounds for frozen MIS FIR; not device tolerances.

The varying model permits independent gain/phase for EACH input sample. The
constant model requires a common gain/phase throughout a sweep. Window extrema
are exact in real arithmetic; a fixed witness provides a sufficient sweep alarm.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from mis_sample_benchmark import KERNELS, load, group

ROOT = Path(__file__).resolve().parent
SCENARIOS = ((0., 0.), (.1, 0.), (.5, 0.), (1., 0.), (0., .001),
             (0., .01), (.1, .001), (.5, .01), (1., .02))


def signed_bounds(a, b, degrees, gain):
    """Range of g*(a*cos(t)+b*sin(t)), |t|<=degrees, |g-1|<=gain."""
    a, b = np.broadcast_arrays(np.asarray(a, dtype=float), np.asarray(b, dtype=float))
    if (not np.isfinite(a).all() or not np.isfinite(b).all() or
            not np.isfinite(degrees) or not 0 <= degrees <= 90 or
            not np.isfinite(gain) or not 0 <= gain < 1):
        raise ValueError('invalid bound')
    t = np.deg2rad(degrees)
    c, s = np.cos(t), np.sin(t)
    y, r = abs(b), np.hypot(a, b)
    hi = np.where(np.arctan2(y, a) <= t, r, a*c+y*s)
    lo = np.where(np.arctan2(y, -a) <= t, -r, a*c-y*s)
    lo = np.minimum(lo*(1-gain), lo*(1+gain))
    hi = np.maximum(hi*(1-gain), hi*(1+gain))
    if not np.isfinite(lo).all() or not np.isfinite(hi).all():
        raise ValueError('bound overflow')
    return lo, hi


def absolute_bounds(lo, hi):
    return np.maximum(0., np.maximum(lo, -hi)), np.maximum(abs(lo), abs(hi))


def envelope(a, b, k, degrees, gain, varying):
    """Return signed FIR interval, independently of decision threshold."""
    a, b, k = map(lambda x: np.asarray(x, dtype=float), (a, b, k))
    if (a.ndim != 1 or a.shape != b.shape or k.ndim != 1 or not len(k)
            or len(a) < len(k) or not np.isfinite(k).all()):
        raise ValueError('invalid window')
    if varying:
        lo, hi = signed_bounds(a, b, degrees, gain)
        p, n = np.maximum(k, 0.), np.minimum(k, 0.)
        low = np.convolve(lo, p, 'valid') + np.convolve(hi, n, 'valid')
        high = np.convolve(hi, p, 'valid') + np.convolve(lo, n, 'valid')
    else:
        low, high = signed_bounds(np.convolve(a, k, 'valid'),
                                  np.convolve(b, k, 'valid'), degrees, gain)
    # Conservative numerical slack, not an interval-arithmetic proof. Local
    # absolute scale avoids a tolerance independent of signal magnitude.
    scale = np.convolve((abs(a)+abs(b))*(1+gain), abs(k), 'valid')
    slack = 16 * (len(k)+1) * np.finfo(float).eps * scale
    if not np.isfinite(low).all() or not np.isfinite(high).all() or not np.isfinite(slack).all():
        raise ValueError('nonfinite FIR interval')
    return low-slack, high+slack


def smooth_envelope(a, b, k, degrees, gain, phase_step, gain_step):
    """Bound with an additional per-sample slew limit (degrees, fractional gain).

    Compare each sample to the window-end phase/gain, then intersect with the
    independent-sample interval. Exact slew-constrained extrema are not claimed.
    """
    if not np.isfinite([phase_step, gain_step]).all() or min(phase_step, gain_step)<0:
        raise ValueError('invalid slew bound')
    fixed_lo, fixed_hi = envelope(a,b,k,degrees,gain,False)
    free_lo, free_hi = envelope(a,b,k,degrees,gain,True)
    a,b,k = map(lambda x: np.asarray(x,dtype=float),(a,b,k))
    age = np.arange(len(k),dtype=float)  # k[0] multiplies latest sample
    delta_phase = np.deg2rad(np.minimum(2*degrees, age*phase_step))
    delta_gain = np.minimum(2*gain, age*gain_step)
    weight = abs(k)*(delta_gain+(1+gain)*2*np.sin(delta_phase/2))
    error = np.convolve(np.hypot(a,b),weight,'valid')
    error *= 1+16*(len(k)+1)*np.finfo(float).eps
    low, high = np.maximum(free_lo,fixed_lo-error), np.minimum(free_hi,fixed_hi+error)
    if not np.isfinite(low).all() or not np.isfinite(high).all() or np.any(low>high):
        raise ValueError('invalid smooth interval')
    return low,high


def classify(a, b, limit, degrees, gain, varying, slew=None):
    if not np.isfinite(limit) or limit <= 0:
        raise ValueError('positive threshold required')
    bounds = [absolute_bounds(*(envelope(a,b,k,degrees,gain,varying) if slew is None else
                               smooth_envelope(a,b,k,degrees,gain,*slew))) for k in KERNELS]
    lower = max(float(lo.max()) for lo, _ in bounds)
    upper = max(float(hi.max()) for _, hi in bounds)
    return 'guaranteed_alarm' if lower > limit else 'guaranteed_quiet' if upper <= limit else 'unresolved'


def run(archive):
    with archive.open('rb') as f:
        sha = hashlib.file_digest(f, 'sha256').hexdigest()
    frozen = json.loads((ROOT/'mis_sample_v092.json').read_text())
    if sha != frozen['archive_sha256']:
        raise ValueError('archive digest mismatch')
    rows = load(archive)
    counts = {}; folds = {}; checks = 0; smooth_checks = 0
    slews = {'slow': (.001, .00001), 'fast': (.01, .0001)}
    for soil, depth, label, z in rows:
        fold = frozen['folds'][soil]
        u, v = fold['axis']; limit = fold['operating_points']['0.02']['limits']['projected']
        a, b = z.real*u+z.imag*v, z.real*v-z.imag*u
        nominal = max(abs(np.convolve(a, k, 'valid')).max() for k in KERNELS) > limit
        for degrees, gain in SCENARIOS:
            key = f'{degrees:g}deg/{gain:g}gain'
            constant = classify(a,b,limit,degrees,gain,False)
            varying = classify(a,b,limit,degrees,gain,True)
            # The varying domain contains the constant domain; any guarantee
            # must also hold at nominal. Numerical slack is identical.
            if varying != 'unresolved' and varying != constant:
                raise AssertionError('nested domains disagree')
            modes = [('constant',constant),('varying',varying)]
            if degrees>0 and gain>0:
                for name,slew in slews.items():
                    status=classify(a,b,limit,degrees,gain,True,slew)
                    if (varying!='unresolved' and status!=varying or
                            status!='unresolved' and status!=constant):
                        raise AssertionError('slew domain contradicts nested domains')
                    modes.append((name,status)); smooth_checks+=1
            for mode, status in modes:
                if (status == 'guaranteed_alarm' and not nominal or
                        status == 'guaranteed_quiet' and nominal):
                    raise AssertionError('nominal contradicts interval')
                checks += int(mode in ('constant','varying'))
                for table in (counts, folds.setdefault(soil,{})):
                    for tag in [group(label)]+(['coins/'+depth] if group(label)=='coins' else []):
                        c = table.setdefault(key,{}).setdefault(mode,{}).setdefault(tag,dict(n=0,nominal_alarm=0,guaranteed_alarm=0,guaranteed_quiet=0,unresolved=0))
                        c['n'] += 1; c['nominal_alarm'] += int(nominal); c[status] += 1
    for mode in ('constant','varying'):
        for tag in ('coins','empty','other_metal','wood','rock'):
            c=counts['0deg/0gain'][mode][tag]
            if [c['nominal_alarm'],c['n']] != frozen['pooled']['0.02']['projected'][tag] or c['unresolved']:
                raise AssertionError('baseline mismatch')
    return dict(archive_sha256=sha,sweeps=len(rows),scenarios=SCENARIOS,checks=checks,smooth_checks=smooth_checks,slews=slews,counts=counts,folds=folds,
                scope='Reused MIS2019, frozen axes and thresholds; synthetic gain/phase uncertainty, not measured ground or hardware. Varying allows arbitrary independent sample errors, not a probability or expected physical drift. Slew limits are hypothetical per-sample bounds, not measured rates. Unresolved is not a failure. Exact per-window extrema in real arithmetic; conservative fixed-witness sweep lower bound; floating-point slack is not formal verified interval arithmetic.')

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=run(a.archive)
    with a.output.open('x') as f: json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
