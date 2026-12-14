"""Synthetic single-frequency I/Q sweep detection; no device I/O or vendor code.
Requires NumPy. All scores use the same search interval; centered FIR outputs
are realizable with a fixed delay, not zero-latency live estimates.
"""
import json
import math
import numpy as np

RATE = 200
N = 600
T = np.arange(N) / RATE
SEARCH = (T >= .8) & (T <= 2.2)
WIDTHS = (.045, .09, .18)  # Gaussian standard deviation, seconds
MODES = ('peak_ema', 'matched_ema', 'matched_detrended')
REGIMES = ('white', 'colored', 'ground_wave', 'ground_step')
AMPLITUDES = (.06, .12, .24)


def kernel(width, detrend=False):
    # Symmetric, finite support; remove constant and linear trends if requested.
    x = np.arange(-round(3*width*RATE), round(3*width*RATE)+1, dtype=float)
    k = np.exp(-.5*(x/(width*RATE))**2)
    if detrend:
        k -= k.mean()
        k -= x * np.dot(x, k) / np.dot(x, x)
    return k / np.linalg.norm(k)


BANK = {d: [kernel(w, d) for w in WIDTHS] for d in (False, True)}


def scores(samples):
    samples = np.asarray(samples, dtype=complex)
    if samples.shape != (N,) or not np.isfinite(samples).all():
        raise ValueError('expected one finite 600-sample complex sweep')
    alpha = -math.expm1(-1/(RATE*.2))
    base = samples[0]
    residual = np.empty(N, dtype=complex)
    for i, s in enumerate(samples):
        residual[i] = s-base
        base += alpha*residual[i]
    def bank(x, d):
        return np.max([np.abs(np.convolve(x,k,mode='same')) for k in BANK[d]],axis=0)
    return {'peak_ema': np.abs(residual), 'matched_ema': bank(residual,False),
            'matched_detrended': bank(samples,True)}


def blank(rng, regime):
    noise = .05*(rng.normal(size=N)+1j*rng.normal(size=N))
    rho = 0.0 if regime == 'white' else .8
    if rho:
        for i in range(1,N):
            noise[i] = rho*noise[i-1]+math.sqrt(1-rho*rho)*noise[i]
    axis = np.exp(1j*rng.uniform(0,2*np.pi))
    ground = axis*(rng.uniform(-.2,.2)+rng.uniform(-.15,.15)*T)
    if regime in ('ground_wave','ground_step'):
        ground = ground + axis*.22*np.sin(2*np.pi*rng.uniform(.45,1.4)*T+rng.uniform(0,2*np.pi))
    if regime == 'ground_step':
        ground = ground + axis*rng.uniform(.18,.55)*(T>=rng.uniform(.8,2.2))
        # brief impulse interference, separate from the ground step
        j = rng.integers(170,430)
        noise[j] += rng.uniform(.1,.5)*np.exp(1j*rng.uniform(0,2*np.pi))
    return noise+ground


def target(rng):
    center = rng.uniform(1.15,1.85)
    width = rng.uniform(.035,.21)
    skew = rng.uniform(.65,1.5)
    z = (T-center)/np.where(T<center,width,width*skew)
    return center, np.exp(-.5*z*z)*np.exp(1j*rng.uniform(0,2*np.pi))


def threshold(values, false_rate=.05):
    """Conservative empirical quantile; strict > is the decision rule."""
    x = np.sort(np.asarray(values,dtype=float))
    if x.size == 0 or not np.isfinite(x).all() or not 0 < false_rate < 1:
        raise ValueError('invalid calibration')
    return float(x[math.ceil((1-false_rate)*len(x))-1])


def experiment(n_cal=300,n_test=300, *, regime_oracle=False, test_seed=86002):
    # Parameters fixed in advance. Separate seeds for calibration and evaluation.
    calibration = {r:{m:[] for m in MODES} for r in REGIMES}
    cal_rng = np.random.default_rng(86001)
    for r in REGIMES:
        for _ in range(n_cal):
            for m,s in scores(blank(cal_rng,r)).items():
                calibration[r][m].append(float(s[SEARCH].max()))
    thresholds = {r:{m:threshold(calibration[r][m] if regime_oracle else [v for rr in REGIMES for v in calibration[rr][m]]) for m in MODES} for r in REGIMES}
    rng = np.random.default_rng(test_seed)
    result = {}
    for r in REGIMES:
        counts = {m: {'false':0,'near_blank':0,'hits':[0]*len(AMPLITUDES),'any_alarm':[0]*len(AMPLITUDES)} for m in MODES}
        for _ in range(n_test):
            b = blank(rng,r)
            c,p = target(rng)
            near = SEARCH & (abs(T-c)<=.20)
            for m,s in scores(b).items():
                counts[m]['false'] += int(s[SEARCH].max()>thresholds[r][m])
                counts[m]['near_blank'] += int(s[near].max()>thresholds[r][m])
            for i,a in enumerate(AMPLITUDES):
                for m,s in scores(b+a*p).items():
                    counts[m]['hits'][i] += int(s[near].max()>thresholds[r][m])
                    counts[m]['any_alarm'][i] += int(s[SEARCH].max()>thresholds[r][m])
        result[r] = counts
    pooled = {m:{'false':sum(result[r][m]['false'] for r in REGIMES),
                 'near_blank':sum(result[r][m]['near_blank'] for r in REGIMES),
                 'hits':[sum(result[r][m]['hits'][i] for r in REGIMES) for i in range(len(AMPLITUDES))],
                 'any_alarm':[sum(result[r][m]['any_alarm'][i] for r in REGIMES) for i in range(len(AMPLITUDES))]} for m in MODES}
    return dict(synthetic=True,rate_hz=RATE,cal_seed=86001,test_seed=test_seed,regime_oracle=regime_oracle,
                cal_per_regime=n_cal,test_per_regime=n_test,amplitudes=AMPLITUDES,
                threshold=thresholds,regimes=result,pooled=pooled,
                max_fir_delay_samples=max(len(k)//2 for k in BANK[True]),
                limits='Synthetic arbitrary units; no Minelab data. Paired amplitudes share noise. Local hit = any threshold crossing within ±0.20s, not proof of causality or target classification. Pooled calibration does not enforce 5% per regime or held-out; oracle calibration assumes regime is known, not a deployable classifier. Centered FIR requires delay; no embedded benchmark.')


if __name__=='__main__':
    print(json.dumps({"pooled_calibration":experiment(),
                      "oracle_calibration":experiment(regime_oracle=True,test_seed=86003)},
                     indent=2,allow_nan=False))
