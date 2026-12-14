"""Synthetic I/Q only. Score at t is available at t + filter delay."""
import json
import numpy as np
from sweep_detection_experiment import RATE, N, T, SEARCH, REGIMES, AMPLITUDES, blank, target, kernel, threshold
WIDTHS = (.025, .045, .075)
KERNELS = tuple(kernel(w, True) for w in WIDTHS)
DELAY = max(len(k)//2 for k in KERNELS)
OFFSETS = np.arange(50, 111, 5)
MODES = ('long_fixed', 'short_fixed', 'short_adaptive')
LONG = tuple(kernel(w, True) for w in (.045, .09, .18))
IDX = np.flatnonzero(SEARCH)


def scores(x):
    x = np.asarray(x, dtype=complex)
    if x.shape != (N,) or not np.isfinite(x).all():
        raise ValueError('expected finite complex sweep')
    def bank(ks):
        return np.max([np.abs(np.convolve(x, k, 'same')) for k in ks], axis=0)
    short = bank(KERNELS)
    long = bank(LONG)
    # Past reference scores only; guard reduces contamination by nearby target.
    scale = np.maximum(np.median(short[IDX[:,None]-OFFSETS], axis=1), .01)
    return dict(long_fixed=long[IDX], short_fixed=short[IDX], short_adaptive=short[IDX]/scale)


def sample_blank(rng, regime):
    b = blank(rng, regime)*rng.uniform(.5, 2)
    if regime in ('ground_wave','ground_step'):
        b = b*(1+rng.uniform(0,1.5)*np.clip((T-rng.uniform(.9,1.7))/.15,0,1))
    return b


def run(n_cal=300,n_test=400):
    cal_rng = np.random.default_rng(87001)
    cal = {m:[] for m in MODES}
    for r in REGIMES:
        for _ in range(n_cal):
            for m,s in scores(sample_blank(cal_rng,r)).items():
                cal[m].append(float(s.max()))
    limits = {m:threshold(v) for m,v in cal.items()}
    rng=np.random.default_rng(87002)
    results={}
    for r in REGIMES:
        counts={m:dict(false=0,near_blank=0,hits=[0]*len(AMPLITUDES),paired_gain=[0]*len(AMPLITUDES),paired_loss=[0]*len(AMPLITUDES)) for m in MODES}
        for _ in range(n_test):
            b=sample_blank(rng,r); c,p=target(rng)
            near=abs(T[IDX]-c)<=.20
            base=scores(b)
            for m,s in base.items():
                counts[m]['false']+=int(s.max()>limits[m])
                counts[m]['near_blank']+=int(s[near].max()>limits[m])
            for j,a in enumerate(AMPLITUDES):
                for m,s in scores(b+a*p).items():
                    hit=s[near].max()>limits[m]; old=base[m][near].max()>limits[m]
                    counts[m]['hits'][j]+=int(hit)
                    counts[m]['paired_gain'][j]+=int(hit and not old)
                    counts[m]['paired_loss'][j]+=int(old and not hit)
        results[r]=counts
    pooled={m:{k:np.sum([results[r][m][k] for r in REGIMES],axis=0).tolist() for k in results[REGIMES[0]][m]} for m in MODES}
    return dict(synthetic=True,rate_hz=RATE,cal_seed=87001,test_seed=87002,cal_per_regime=n_cal,test_per_regime=n_test,amplitudes=AMPLITUDES,thresholds=limits,short_delay_samples=DELAY,long_delay_samples=max(len(k)//2 for k in LONG),reference_offsets=OFFSETS.tolist(),regimes=results,pooled=pooled)

if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))
