"""Synthetic target-aware I/Q baseline tracking, independent of vendor firmware."""
import json
import math
import random
from ground_tracking_model import simulate


def track(samples, rate, tau, threshold, max_hold_s, initial=0j):
    """Freeze baseline on large residuals, then use bounded updates until release.

    The timeout prevents indefinite freezing on a persistent ground step. It does
    not distinguish a target from ground; the bounded update may absorb either.
    Returns causal residuals and per-sample freeze flags.
    """
    if not all(math.isfinite(x) and x > 0 for x in
               (rate, tau, threshold, max_hold_s)):
        raise ValueError('parameters must be positive and finite')
    alpha = -math.expm1(-1 / (rate * tau))
    limit = max(1, round(rate * max_hold_s))
    baseline = complex(initial)
    if not math.isfinite(abs(baseline)):
        raise ValueError('nonfinite initial baseline')
    residuals, frozen = [], []
    streak = 0
    for sample in samples:
        e = complex(sample) - baseline
        magnitude = abs(e)
        if not math.isfinite(magnitude):
            raise ValueError('nonfinite input or residual')
        residuals.append(e)
        if magnitude <= threshold:
            streak = 0
            baseline += alpha * e
            frozen.append(False)
        elif streak < limit:
            streak += 1
            frozen.append(True)
        else:
            baseline += alpha * e * (threshold / magnitude)
            frozen.append(False)
    return residuals, frozen


def rms(values):
    return math.sqrt(sum(abs(v)**2 for v in values) / len(values))


def experiment():
    """Paired counterfactual trials: identical noise/ground with and without target."""
    rate = 200
    n = 12 * rate
    a, b = 3 * rate, 4 * rate
    jump = 7 * rate
    rows = []
    for slope, step, noise in ((.2, 0, .03), (.2, .8, .03), (.2, .8, .12)):
        for amplitude in (.12, .35, 1.):
            for phase in (0., math.pi/2):
                g = random.Random(451)
                blank = [1j*(slope*i/rate + (step if i >= jump else 0)) +
                         complex(g.gauss(0, noise), g.gauss(0, noise)) for i in range(n)]
                target = amplitude * complex(math.cos(phase), math.sin(phase))
                signal = [v + (target if a <= i < b else 0j) for i,v in enumerate(blank)]
                for mode in ('fast', 'slow', 'gated'):
                    if mode == 'gated':
                        s, flags = track(signal, rate, .2, .22, 1.2)
                        z, zflags = track(blank, rate, .2, .22, 1.2)
                    else:
                        tau = .2 if mode == 'fast' else 5.
                        s, z = simulate(signal, rate, tau), simulate(blank, rate, tau)
                        flags = zflags = [False]*n
                    # Project the incremental output onto the known target phase.
                    # This rejects quadrature ground energy rather than counting it as target.
                    retention = sum(((s[i]-z[i])*target.conjugate()).real / amplitude**2
                                    for i in range(a,b))/(b-a)
                    rows.append(dict(mode=mode, slope=slope, step=step, noise_sigma=noise,
                        target_amplitude=amplitude, target_phase_rad=phase,
                        target_retention_pct=round(100*retention, 4),
                        blank_rms_before_jump=round(rms(z[rate:jump]),6),
                        blank_rms_after_jump=round(rms(z[jump:]),6),
                        blank_freeze_pct=round(100*sum(zflags)/n,4),
                        target_window_freeze_pct=round(100*sum(flags[a:b])/(b-a),4),
                        post_target_ghost_rms=round(rms([s[i]-z[i] for i in range(b,b+rate)]),6)))
    return dict(synthetic=True, sample_rate_hz=rate, noise_seed=451,
                gated_tau_s=.2, threshold=.22, max_hold_s=1.2,
                rows=rows, limitations='Single noise realization per scenario, ideal rectangular complex target, arbitrary normalized units; no depth, VDI or vendor DSP inference.')


if __name__ == '__main__':
    print(json.dumps(experiment(), indent=2, allow_nan=False))
