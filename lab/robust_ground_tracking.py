"""Bounded synthetic I/Q experiment; no vendor code, no device I/O."""
import json
import math
import random
import statistics
from collections import deque
from adaptive_ground_tracking import track, rms
from ground_tracking_model import simulate


def robust_track(samples, rate=200, *, ground_axis=None):
    """Causal robust noise estimate, hysteresis, persistence and bounded hold.

    ground_axis is an externally supplied unit direction (an idealized prior).
    First differences estimate per-axis Gaussian noise with a robust median.
    Thresholds use previous samples only. After timeout, normal tracking resumes
    until a below-release sample rearms the gate. No target labels are used.
    """
    if not math.isfinite(rate) or rate <= 0:
        raise ValueError('invalid rate')
    axis = None if ground_axis is None else complex(ground_axis)
    if axis is not None and (not math.isfinite(abs(axis)) or abs(axis) == 0):
        raise ValueError('invalid ground axis')
    if axis is not None:
        axis /= abs(axis)
    alpha = -math.expm1(-1 / (rate * .2))
    window = max(8, round(.5 * rate))
    update_every = max(1, round(.05 * rate))
    persistence = max(1, round(.025 * rate))
    release_count = max(1, round(.04 * rate))
    limit = max(1, round(1.2 * rate))
    dx, dy = deque(maxlen=window), deque(maxlen=window)
    baseline, previous = 0j, None
    sigma = .03
    state, high, low, held = 'ready', 0, 0, 0
    residual, flags = [], []
    for i, sample in enumerate(samples):
        sample = complex(sample)
        e = sample - baseline
        if not math.isfinite(abs(e)):
            raise ValueError('nonfinite input or residual')
        if i % update_every == 0 and len(dx) == window:
            sigma = max(.005, (statistics.median(dx) + statistics.median(dy)) / (2 * .9538725524))
        # An idealized ground-axis prior makes the along-ground channel less
        # sensitive. It cannot distinguish a target parallel to that direction.
        if axis is None:
            score = abs(e)
        else:
            rotated = e * axis.conjugate()
            score = math.hypot(.5 * rotated.real, rotated.imag)
        enter, exit_ = max(.065, 3.5 * sigma), max(.04, 2.0 * sigma)
        high = high + 1 if score >= enter else 0
        low = low + 1 if score <= exit_ else 0
        if state == 'ready' and high >= persistence:
            state, held = 'hold', 0
        if state != 'ready' and low >= release_count:
            state, held, high = 'ready', 0, 0
        if state == 'hold' and held >= limit:
            state = 'recover'
        freeze = state == 'hold'
        if freeze:
            held += 1
        else:
            baseline += alpha * e
        residual.append(e)
        flags.append(freeze)
        if previous is not None:
            delta = sample - previous
            dx.append(abs(delta.real)); dy.append(abs(delta.imag))
        previous = sample
    return residual, flags


MODES = ('fast', 'slow', 'gated_v045', 'robust', 'robust_phase')
SEEDS = (731, 997, 2027, 4093, 8123)


def experiment():
    """Frozen parameters, independent seeds, paired blank/target counterfactuals."""
    rate, n, a, jump = 200, 2400, 600, 1400
    rows = []
    for seed in SEEDS:
        for step, noise in ((0, .03), (.8, .03), (.8, .12)):
            rng = random.Random(seed)
            blank = [1j*(.2*i/rate + (step if i >= jump else 0)) +
                     complex(rng.gauss(0, noise), rng.gauss(0, noise)) for i in range(n)]
            for mode in MODES:
                if mode in ('fast', 'slow'):
                    def run(x): return simulate(x, rate, .2 if mode == 'fast' else 5.), [False]*n
                elif mode == 'gated_v045':
                    def run(x): return track(x, rate, .2, .22, 1.2)
                else:
                    def run(x): return robust_track(x, rate, ground_axis=1j if mode == 'robust_phase' else None)
                z, zflags = run(blank)
                for amp in (.12, .35, 1.):
                    for phase in (0., math.pi/4, math.pi/2):
                        for dwell in (.25, 1.):
                            b = a + round(rate*dwell)
                            t = amp*complex(math.cos(phase), math.sin(phase))
                            s, _ = run([v+(t if a<=i<b else 0j) for i,v in enumerate(blank)])
                            retention = 100*sum(((s[i]-z[i])*t.conjugate()).real/amp**2 for i in range(a,b))/(b-a)
                            rows.append(dict(seed=seed, step=step, noise=noise, mode=mode, amplitude=amp,
                                phase=phase, dwell=dwell, retention_pct=retention,
                                blank_freeze_pct=100*sum(zflags)/n,
                                blank_rms_after_jump=rms(z[jump:]),
                                ghost_rms=rms([s[i]-z[i] for i in range(b,b+rate)])))
    def mean(items, key): return round(statistics.mean(r[key] for r in items), 5)
    summary = {}
    for mode in MODES:
        subset = [r for r in rows if r['mode']==mode]
        summary[mode] = dict(weak_retention_pct=mean([r for r in subset if r['amplitude']==.12], 'retention_pct'),
            strong_retention_pct=mean([r for r in subset if r['amplitude']==1.], 'retention_pct'),
            high_noise_blank_freeze_pct=mean([r for r in subset if r['noise']==.12], 'blank_freeze_pct'),
            high_noise_blank_rms=mean([r for r in subset if r['noise']==.12], 'blank_rms_after_jump'),
            ghost_rms=mean(subset,'ghost_rms'))
    return dict(synthetic=True, sample_rate_hz=rate, seeds=SEEDS, summary=summary, rows=rows,
                limitations='Idealized fixed ground direction, Gaussian noise and rectangular targets; independent seeds not independent physical evidence; no tuning on these outcomes or commercial inference.')


if __name__ == '__main__':
    print(json.dumps(experiment(), indent=2, allow_nan=False))
