> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.128 — joint gain/phase robustness with time variation

Base v0.127; PROJECT_RULES.md reviewed; GLOBAL_PROJECT_STANDARD.md not present. No device yet, no new hardware evidence, no production DSP or thresholds changed. This iteration addresses a specific limitation of v0.124: constant rotation commutes with linear FIR filtering; time-varying rotation generally does not. In particular a large DC/ground component can enter the zero-mean FIR after varying phase modulation. This is NOT a physical mineralization model.

## Models and proof scope
- For projected samples `a,b` and a bounded phase `theta`, positive gain `g`, the signed projection is `g*(a*cos(theta)+b*sin(theta))`. Evaluate endpoints and stationary extrema in the phase interval, then gain endpoints.
- Constant error: convolve the two projected components before taking extrema. Independent errors per sample: propagate exact signed sample intervals through positive and negative FIR weights. This is exact per window in real arithmetic because the sample errors can be chosen independently. The arbitrary model is intentionally adversarial, not a random-noise distribution or realistic measured drift.
- Slew-limited errors: additional hypothetical adjacent-sample phase and fractional gain bounds. Compare each sample against the window-end gain and phase; the complex multiplier difference is bounded by `delta_gain + (1+gain_bound)*2*sin(delta_phase/2)`. Weighted sum gives a conservative interval; intersect with independent-sample interval. Not exact slew-constrained extrema. Two rates: slow .001 degree/sample and .00001 fractional gain/sample; fast .01 and .0001. These are not measured temporal rates; actual baseband sampling rate is unknown.
- Absolute FIR interval gives a lower and upper envelope. Maximum lower bound across all windows is a sufficient fixed-witness alarm guarantee; maximum upper bound gives a quiet guarantee if <= threshold. Unresolved does not imply a missed target or an actual false alarm. Numerical slack based on local scale and kernel length reduces rounding issues; not machine-verified interval arithmetic. Results refer to whole-sweep alarms, not localization or independent observations.

## Results
SHA-256 pinned MIS2019 archive, 1089 single-channel sweeps, frozen v0.92 held-soil projections and thresholds. 9 gain/phase ranges × 2 models = 19,602 decisions; 3 mixed ranges × 2 slew models = 6,534 additional decisions. Nominal counts match v0.92, and nested-domain consistency checked for every sweep. Counts below: guaranteed alarm among 225 coin sweeps / among 76 10cm coin sweeps / guaranteed quiet among 174 empty sweeps.

| Bound | Constant | Independent sample | Slow slew | Fast slew |
|---|---|---|---|---|
| 0 | 225/76/168 | 225/76/168 | — | — |
| ±0.1 deg | 225/76/166 | 224/75/84 | — | — |
| ±0.5 deg | 225/76/160 | 204/55/57 | — | — |
| ±1 deg | 225/76/147 | 182/33/8 | — | — |
| ±0.1 deg, ±0.1% gain | 225/76/166 | 224/75/84 | 224/75/88 | 224/75/84 |
| ±0.5 deg, ±1% gain | 225/76/159 | 203/54/56 | 223/74/62 | 203/54/57 |
| ±1 deg, ±2% gain | 225/76/145 | 180/31/3 | 222/73/61 | 180/31/3 |

Constant gain/phase tolerance is insufficient to establish time-varying stability. Slew control improves the conservative guaranteed coin count, but does not restore empty-ground guarantees. No recommendation to set a particular physical calibration tolerance without measured phase/gain spectrum and sample rate. No tuning, promotion, or firmware modification. Do not treat repeated MIS2019 analysis as independent evidence.

## Verification
`OPENBLAS_NUM_THREADS=1 python -m pytest -q test_mis_joint_margin.py test_mis_overlap_phase_v124.py test_mis_sample_benchmark.py test_iq_calibration_guard.py test_iq_calibration_v126.py` — 66 PASS, 13 new. Includes scalar grid checks, v0.124 parity, all 32 gain vertices of an asymmetric small filter, 1,440 random slew-limited sequences (116,640 window comparisons), nested intervals, zero slew, DC modulation counterexample, input validation. Reproduce with `OPENBLAS_NUM_THREADS=1 python mis_joint_margin.py /path/MIS2019.zip --output fresh-joint.json`. Existing ARM binary and primary DSP unchanged; no redundant regression. No device access, native ADC capture, factory executable or verified recovery. No user action before delivery.
