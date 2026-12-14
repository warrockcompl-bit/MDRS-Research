> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.149 — paired separation at calibrated blank false alarm

Source v0.148, PROJECT_RULES retained. GLOBAL_PROJECT_STANDARD.md absent. No device I/O, native ADC, firmware or new physical data. Unchanged C99 and all prior evidence.

## Method
`xterra_pair_resolution_v149.py` reads the exact two symmetric half-tables in xterra_iq_decimator.c (SHA256 in JSON), reconstructs the full FIR and applies causal convolution to synthetic contiguous 480 Hz complex I/Q. Output magnitude is scored on the same 120 Hz center-time grid, with full filter support; this isolates the final FIR, not weighted demodulation or factory behavior. Unfiltered subsampling is a diagnostic control, not the production baseline. Delay is compensated for scoring only; actual availability still differs by 8.33 ms. No target labels used for threshold selection.

Each of two noise conditions has independent seeded streams for 2,000 blank calibration runs, 2,000 held-out blank runs, single targets and pairs. Common realizations across filters. One trial is 1 s, score window 0.25625–0.7479167 s (60 output samples). White complex Gaussian RMS 0.18; interference condition Gaussian RMS 0.28 plus random-phase complex tones at 115/235 Hz (amplitude 0.5 each) and 7 Hz (0.06). Each filter/condition uses the ceil((n+1)*0.95) order statistic of calibration-window maxima, with strictly greater threshold for trial false alarms. This targets equal marginal false-alarm probability under matched exchangeable noise, not exactly equal realized rates. Phase and jitter randomization and all model values are synthetic design choices, not physical calibration.

Pairs: Gaussian envelope sigma 10/25 ms, amplitude 1 and 1/0.4, relative phase 0/90/180 degrees, spacing 15/25/35/45/60/80/100 ms, random common sub-sample offset. 84 cases x 256 independent trials per noise condition, 43,008 pairs total. Each variant gets the same pairs and noise. Strict success = exactly two interior local maxima above blank threshold, separated by at least two 120 Hz sample steps, valley <=80% of the smaller peak, both maxima matched within min(12.5 ms, spacing/3) of their true centers. Single-target controls use the same two-peak rule without center matching: 256 trials per width/condition. These criteria are deliberately fixed and are not calibrated to detector audio or target ID. No optimization over these results.

## Results
| Condition | Bypass | FIR49 | FIR41 |
|---|---:|---:|---:|
| Held blank false alarms / 2000 white | 113 | 80 | 80 |
| Held blank false alarms / 2000 interference | 102 | 87 | 89 |
| Resolved / 21504 white | 6121 | 11619 | 11630 |
| Resolved / 21504 interference | 391 | 10387 | 10403 |
| Total resolved / 43008 | 6512 | 22006 | 22033 |
| False split / 1024 single-target trials | 56 | 39 | 38 |

Paired discordance (41-only vs 49-only): white 55 vs 44; interference 72 vs 56; total 127 vs 100. Aggregate +27/43008 = +0.0628 percentage points, descriptive grid average only (not a real target distribution). For weak second target (0.4 amplitude), same phase, sigma 10 ms, spacing 35 ms, FIR41 loses to FIR49: white 128 vs 146 / 256; interference 122 vs 132 / 256. At 25 ms both fail this same case; at 45 ms both are similar. No robust separation advantage for FIR41; no promotion. Its already demonstrated shorter delay/state are still useful independent design tradeoffs. No claim of equal actual FPR or physical separation improvement. No conversion of time spacing to centimeters without measured sweep trajectory and footprint. Gaussian shapes, additive complex signals and stationary per-trial noise omit soil, target interactions, nonlinear upstream ratio, validity gates and real EMI transients.

## Physical validation gate
Official X-Terra Pro product specification lists recovery speed 1–3 (https://www.minelab.eu/en-GLOBAL/metal-detectors/x-terra-pro-metal-detector/p/255536). Existing BENCH_PROTOCOL.md and SWEEP_AUDIO_EVIDENCE_v047.md already describe controlled speed and paired trials; use those, not a duplicate harness. After delivery measure blank, single coin, two coins and coin+iron under all three factory recovery settings, with frozen sensitivity, mode, coil, height, speed and geometry. Randomize placements and preserve separate outcomes for true pairs, false split of single targets, and blank alerts. Audio/ID can support physical comparisons but cannot establish raw I/Q or filter architecture. No new compatible waveform dataset found in this search. No hardware action now.

## Verification
`OPENBLAS_NUM_THREADS=1 python -m pytest -q test_xterra_pair_resolution_v149.py test_xterra_short_fir_v148.py` => 14 passed (9 new + 5 existing). Reproduce JSON via `OPENBLAS_NUM_THREADS=1 python xterra_pair_resolution_v149.py > xterra_pair_resolution_v149.json`. Existing C99 unchanged; only relevant FIR regression repeated. No actual MCU timing measured. Factory executable, native ADC, recovery and hardware performance remain BLOCKED.
