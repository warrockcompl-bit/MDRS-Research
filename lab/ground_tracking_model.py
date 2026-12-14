"""Synthetic first-order I/Q baseline tracker; no vendor code or device I/O."""
import json
import math


def simulate(samples, rate, tau, initial=0j):
    """Return causal residual before baseline update, with exact EMA coefficient."""
    if not math.isfinite(rate) or not math.isfinite(tau) or rate <= 0 or tau <= 0:
        raise ValueError('rate and tau must be positive and finite')
    alpha = -math.expm1(-1 / (rate * tau))
    baseline = complex(initial)
    if not math.isfinite(abs(baseline)):
        raise ValueError('nonfinite initial baseline')
    residual = []
    for value in samples:
        error = complex(value) - baseline
        if not math.isfinite(abs(error)):
            raise ValueError('nonfinite input or residual')
        residual.append(error)
        baseline += alpha * error
    return residual


def experiment(rate=200):
    """Separate target retention and ground ramp tests; normalized synthetic units."""
    duration = 30
    step = 1 + 0j
    slope = 0.2j
    ground = [slope * (i / rate) for i in range(duration * rate)]
    rows = []
    for tau in (0.2, 1.0, 5.0):
        ground_error = simulate(ground, rate, tau)
        for dwell in (0.1, 0.5, 1.0):
            n = round(rate * dwell)
            residual = simulate([step] * n, rate, tau)
            rows.append({'tau_s': tau, 'target_dwell_s': dwell,
                         'mean_target_retention_pct': round(100 * sum(map(abs, residual)) / n, 3),
                         'last_target_retention_pct': round(100 * abs(residual[-1]), 3),
                         'ground_ramp_end_residual': round(abs(ground_error[-1]), 6)})
    return {'model': 'first_order_ema_pre_update_residual', 'synthetic': True,
            'sample_rate_hz': rate, 'ground_slope_units_per_s': abs(slope),
            'ground_duration_s': duration, 'target_amplitude_units': abs(step),
            'rows': rows, 'limitations': 'Separate idealized noiseless linear tests; no vendor DSP, depth, VDI or device prediction.'}


if __name__ == '__main__':
    print(json.dumps(experiment(), indent=2, allow_nan=False))
