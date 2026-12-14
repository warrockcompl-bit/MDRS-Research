> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.87 — causal adaptive thresholds under unknown interference

Concrete question from v0.86: can shorter FIR filters and a past-only robust background estimate improve detection without a regime oracle? No parameter fitting on test results. Source: Rohling, Radar CFAR Thresholding in Clutter and Multiple Target Situations (1983), https://ieeexplore.ieee.org/document/4102829/ . Adapted principle of local reference statistics, not a claim of a textbook CFAR or Minelab implementation. No new real I/Q or firmware acquired. PROJECT_RULES reviewed.

Protocol: reuse v0.86 signal generator, add sweep gain variation (0.5–2) and smooth gain transitions in ground-wave/step regimes. Three same-input methods: original detrended bank, shorter bank (25/45/75 ms Gaussian sigma), shorter bank divided by median of 13 past score samples (250–550 ms offsets, denominator floor 0.01 arbitrary units). All thresholds calibrated globally on 1200 blank sweeps at nominal 5%, then evaluated on 1600 independent blank sweeps and 4800 paired target sweeps. Seeds 87001 and 87002. Total 22,800 method/sweep evaluations. No oracle. Outputs time-indexed at center; fixed availability delay 225 ms for both short methods, 540 ms for long. No MCU runtime measured. Same ±200 ms local crossing metric as v0.86; paired gain/loss tracks changes versus each method's matching blank, not proof of target attribution. No claim of resolving two targets.

| Method | Blank alarms /1600 | Near blank /1600 | Local weak hits /1600 | Medium | Strong | Delay |
|---|---:|---:|---:|---:|---:|---:|
| Long fixed |79|43|42|42|44|540 ms|
| Short fixed |70|33|35|36|37|225 ms|
| Short adaptive |83|41|39|61|173|225 ms|

Adaptive paired gains/losses: weak 2/4, medium 27/7, strong 141/9. Adaptive pooled false alarms 5.19%; ground-step 67/400 (16.75%); white and colored 0/400 each. Short fixed 4.38% pooled, ground-step 60/400 (15%). Long fixed 4.94% pooled, ground-step 59/400 (14.75%). No method meets per-regime 5% objective. Adaptive strong response improves under synthetic conditions, weak response does not. REJECT for deployment. Short filter reduces algorithmic delay, not measured recovery speed. Background estimator can be contaminated by previous targets, broad targets and abrupt changes. Actual sample rate, noise model, available I/Q and MCU headroom unknown. Do not iterate arbitrary parameters further on this generator; new independent data or hardware evidence is the next meaningful gate. Preserve original firmware and inventory procedure.

Reproduce: `python adaptive_sweep_experiment.py`; `python -m unittest -q test_adaptive_sweep_experiment test_sweep_detection_experiment`. Seven new and nine adjacent tests passed. No full regression.
