> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.106 — compute/latency trade-off and alternative FIR architecture

## Scope and reproducibility
`python mis_efficient_bank.py /path/MIS2019.zip --output fresh_efficient.json`
Uses the pinned original archive (SHA-256 verified), 1,089 selected measured sweeps, held-soil splits and frozen v0.92 projection axes. FIR schedules retain the v0.92 threshold. The new three-box bank gets its own threshold using only the original calibration blanks from the other two soils (rank alpha .02). Parameters are engineering choices, not claims about Minelab. Previously reused dataset: no independent validation.

### Schedule audit
Existing symmetric FIR bank has 25+49+97=171 MAC per full sample after warmup. Evaluate long filters less frequently, retaining every input sample; no interpolation or hold of omitted output values. Masking the full response simulates scheduled output exactly, but does not measure runtime. Tested every phase of each schedule and nominal, synthetic +20% gain and synthetic linear 0–3 degree rotation. 21 schedule variants (including baseline) plus box bank, three scenarios, 1,089 sweeps = 71,874 sweep decisions, not independent measurements.

| Strides (49/97/193 tap filters) | Mean FIR MAC/sample | Nominal coin alarms /225 | Other metal /218 | Empty alarms /174 | Nominal worst first-alarm delay (samples) | p95 delay (samples, worst phase) |
|---|---:|---:|---:|---:|---:|---:|
| 1/1/1 | 171 | 225 | 218 | 6 | 0 | 0 |
| 1/2/4 | 73.75 | 225 | 218 | 6 | 99 | 3 |
| 1/4/8 | 49.375 | 225 | 218 | 5–6 | 103 | 7 |
| 2/4/8 | 36.875 | 225 | 218 | 5–6 | 103 | 7 |

Average MAC reduction ~56.9%, 71.1%, 78.4%, respectively. Worst-phase 1/2/4 delay under synthetic gain shift reached 459 samples. Average operation count does not imply reduced worst-case real-time cost: schedules can coincide. Every candidate retains all coin and other-metal sweep alarms in all three scenarios, but not equivalent alarm timing or pulse shapes. No MCU or actual sample-rate measurement. Do not promote any schedule as default. This audit is not equivalent to input decimation: all original input samples remain available to FIR windows.

### Three-box FIR bank
L2-normalized symmetric center-positive/outer-negative piecewise constant kernel with zero DC, same window lengths. Prefix sums over float64 centered input yield O(1) window evaluation; streaming MCU implementation would require bounded rolling state and numeric drift safeguards. Not a C99 implementation or measured speedup. Nominal 225/225 coin, 217/218 other-metal and 4/174 blank alarms; wood 2/248, rock 5/224. All four blank alarms occur in UnCoop (4/62). Compared to baseline, 224/225 coin sweeps have later first alarms; max delay 521 samples, p95 36.8. Under +20% gain: 22/174 blank; under linear rotation: 34/174 blank and 217/218 other-metal. No qualification. Different kernels and training-only threshold confound attribution; no claim of physical improvement.

### Evidence strength and gate
Previous v0.105 already documented exact paired p=.5 for its two discordant blank outcomes and one-sided 95% binomial upper bound ~5.18% for 4/174 under independence. Repeated measurements and soil clustering further limit inference. No new independent data; no promotion, no new factory DSP access, no hardware claims. C99, firmware diagnostics and thresholds unchanged.

### Tests
`python -m unittest -q test_mis_efficient_bank test_mis_sample_benchmark test_mis_guarded_ground test_mis_stream` — 40 PASS, 10 new. Includes direct convolution equivalence, prefix invariance, schedule subset, exact schedule instants, short streams, DC invariance and normalization. No unrelated regressions rerun.
