"""Offline complex template fitting with linear ground nuisance.
Known templates only; no target detection or detector-specific ID conversion.
"""
import numpy as np
from phase_separation_limits import phase_bound


def fit(samples, templates, error_l2=None, max_condition=100.0):
    """Joint complex LS with constant and linear background.

    error_l2 is an independently established bound on total additive error
    in this window (including model mismatch), NOT estimated from residuals.
    Reject ill-conditioned fits; preserve amplitudes independently of phase.
    """
    y = np.asarray(samples, dtype=complex)
    h = np.asarray(templates, dtype=float)
    if y.ndim != 1 or h.ndim != 2 or h.shape[0] != y.size or not 1 <= h.shape[1] <= 2 or y.size <= h.shape[1]+2:
        raise ValueError('Expected N complex samples and N x 1 or N x 2 real templates')
    if not np.all(np.isfinite(y)) or not np.all(np.isfinite(h)):
        raise ValueError('Nonfinite input')
    if not np.isfinite(max_condition) or max_condition < 1:
        raise ValueError('Invalid condition limit')
    if error_l2 is not None and (not np.isfinite(error_l2) or error_l2 < 0):
        raise ValueError('Invalid error bound')
    g = np.column_stack([np.ones(y.size), np.linspace(-1, 1, y.size)])
    q, _ = np.linalg.qr(g)
    hp = h - q @ (q.T @ h)
    yp = y - q @ (q.T @ y)
    u, s, vh = np.linalg.svd(hp, full_matrices=False)
    # Compare against original scale too: a template equal to the ground
    # basis must be rejected even if roundoff leaves nonzero projected norm.
    tol = np.finfo(float).eps * max(h.shape) * np.linalg.norm(h, 2)
    if s[-1] <= tol or s[0] / s[-1] > max_condition:
        return {'status': 'unidentifiable', 'condition': None if s[-1] <= tol else float(s[0]/s[-1]), 'targets': []}
    w = (vh.T / s) @ u.T
    a = w @ yp
    # Project the linear estimator itself for an exact l2 error gain.
    w = w - (w @ q) @ q.T
    targets = []
    for z, row in zip(a, w):
        gain = float(np.linalg.norm(row))
        bound = None if error_l2 is None else float(error_l2*gain)
        mag = float(abs(z))
        angle = None if mag == 0 else float(np.degrees(np.angle(z)))
        uncertainty = None if bound is None or mag == 0 else phase_bound(bound/mag)
        targets.append({'i': float(z.real), 'q': float(z.imag), 'magnitude': mag,
                        'estimated_phase_deg': angle, 'error_gain_l2': gain,
                        'amplitude_error_bound': bound, 'phase_error_bound_deg': uncertainty,
                        'phase_certified': uncertainty is not None})
    return {'status': 'fit', 'condition': float(s[0]/s[-1]), 'targets': targets,
            'residual_l2': float(np.linalg.norm(yp-hp@a))}


def example():
    """Manufactured exact linear inverse problem, NOT simulated sweep performance."""
    x = np.linspace(-4, 4, 161)
    truth = np.array([1+.5j, -.3+.8j])
    result = []
    for d in (.25, .5, 1, 2):
        h = np.column_stack([np.exp(-.5*(x+d/2)**2), np.exp(-.5*(x-d/2)**2)])
        h /= np.linalg.norm(h, axis=0)
        y = h@truth + (2+3j) + x*(.2-.4j)
        naive = np.linalg.lstsq(h, y, rcond=None)[0]
        r = fit(y, h, error_l2=.1)
        recovered = np.array([t['i']+1j*t['q'] for t in r['targets']])
        result.append({'spacing_sigma': d, 'condition': r['condition'],
                       'max_error_ignoring_ground': float(max(abs(naive-truth))),
                       'max_error_joint_fit': float(max(abs(recovered-truth))),
                       'error_gains': [t['error_gain_l2'] for t in r['targets']],
                       'phase_bounds_deg_at_error_l2_0_1': [t['phase_error_bound_deg'] for t in r['targets']]})
    return {'evidence': 'manufactured_linear_algebra_fixture_not_measured', 'rows': result}

if __name__ == '__main__':
    import json
    print(json.dumps(example(), indent=2, allow_nan=False))
