> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.105 — guarded causal ground tracking and paired gate

Scope: alternative to v0.95/96 batch calibration. No device/firmware access. Use original measured MIS2019 archive, fixed v0.92 reference thresholds and axes. Do not treat repeated measurements or repeated use of this archive as independent confirmation. Project rules unchanged.

## Method
`mis_guarded_ground.py` uses differences 20 samples apart, 256 historical differences, strictly preceding the current FIR window, to estimate slope of quiet vs dominant ground channel. Bound slope to tan(10 degrees); zero correction until complete history or when denominator is too small. Apply one local rotation to both FIR responses for each window, without using current-window samples to fit the rotation. Earlier target signals can contaminate the history. Parameters selected as exploratory engineering assumptions, not tuned on test outcomes. Existing 49/97/193 kernels unchanged. Candidate requires a second FIR bank, historical statistics, extra memory, and division/square root; no MCU profiling. Compare five modes: original; adaptation with original limit; adaptation with independently fitted source-soil blank limit at nominal alpha .02; original with that same raised limit as threshold-only diagnostic control (not a separate calibrated baseline); and pointwise minimum of original and adapted scores with original limit. The consensus is necessarily a subset of the original alarms and cannot create new alarms at any sample. It can delay or suppress true alarms.

## Replay
1089 sweeps x four scenarios x five modes = 21780 sweep decisions, including repeated evaluations, not independent observations. Original blank fit/calibration split, held soil excluded. Nominal plus constant +1 degree rotation, linear 0 to +3 degree rotation over a sweep, +20% gain (each perturbation synthetic). Exact original pooled group counts recovered. Results (empty alarms /174; coin sweep alarms /225; other metal alarms /218):

| Mode | Nominal | +1 deg | Linear rotation | +20% gain |
|---|---|---|---|---|
| Frozen | 6/225/218 | 20/225/218 | 53/225/218 | 29/225/218 |
| Guarded, frozen limit | 34/225/218 | 38/225/218 | 52/225/218 | 60/225/218 |
| Guarded, recalibrated | 2/220/178 | 2/221/178 | 2/221/181 | 5/224/194 |
| Frozen, same raised limit | 0/220/185 | 0/221/190 | 0/223/193 | 0/224/196 |
| Consensus, frozen limit | 4/225/218 | 14/225/218 | 26/225/218 | 29/225/218 |

Candidate recalibrated thresholds ~2.1–2.3 times baseline; threshold-only control outperforms it on the reported counts. Consensus nominal removes two blank alarms, four rock alarms and one wood alarm without losing a coin/other-metal sweep alarm; difficult soil remains 4/62 (6.45%) vs 6/62. Consensus delays 41/225 nominal coin sweep first alarms; median 0, 95th percentile 3.8, maximum 157 samples. Linear rotation blank rate 26/174 vs 53/174 reference; gain robustness unchanged. Two-sided exact paired binomial p=.5 for two discordant blank sweep outcomes; this is descriptive only, repeated runs and soil dependence preclude strong independent statistical inference. One-sided exact 95% binomial upper bound for 4/174 is ~5.18%, assuming independent trials; for 4/62 ~14.16%. No candidate passes all gates. No claim of localization or physical detection improvement. Nominal 225/225 remains sweep-level alarm rate only. C99 unchanged. No promotion.

## Reproduce
`python mis_guarded_ground.py /path/MIS2019.zip --output fresh_guarded.json`
`python -m unittest -q test_mis_guarded_ground test_mis_sample_benchmark test_mis_calibration_stress test_mis_local_calibration test_mis_calibration_refresh` — 39 PASS (11 new). Tests include prefix invariance, disjoint history, warmup, zero-power fallback, known slope, clipping, paired subset and frozen response agreement. No additional regressions for unchanged C99 or firmware parser. Original firmware DSP remains BLOCKED; no new independent measurements or hardware documentation. Preserve first-connection inventory and prior recovery gate. No additional downloads required.
