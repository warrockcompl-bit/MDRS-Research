> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.139 — bounded baseline adaptation

Base v0.138 archive CRC PASS. PROJECT_RULES retained; GLOBAL_PROJECT_STANDARD absent. No device or C99 changes.

## Hypothesis and result
A gated EMA can still absorb weak target tails by accumulating small updates. Add a calibration anchor: clip each gated baseline update to within one robust sigma of the original median. Keep tau=2 s, gate=5 sigma, initial fit and windows identical to v138. This is deliberately a limited-drift candidate, not a general ground tracker. In exact arithmetic, |baseline-anchor| <= cap, so by the reverse triangle inequality |residual| >= |fixed residual|-cap. Fixed residuals strictly above gate+cap cannot be suppressed below gate. Numerical comparisons near the boundary need tolerance. This protects signal relative to fixed background, not true target labels.

Same eight pinned FerroDSP RX recordings as v138 (not new or independent validation). Retrieved again because new algorithm needs actual samples, checked CRC of 72 NPZ entries; API blob identifiers matched pinned list. Local raw GitHub DNS still fails; measured replay in JS, not Python. No source binary redistribution. The new Python implementation has 20 synthetic tests, 22 related existing tests, all 42 PASS. Source: https://github.com/neuroandriyanov/FerroDsp/tree/907ac32dc9f1a54ebd4ebbeb8007841bf90f1b5a/docs/measurements/2026-11-10_11 .

| Stage | Fixed | EMA | Gated | Bounded gated |
|---|---:|---:|---:|---:|
| Copper parallel |2491|483|1368|2212|
| Copper perpendicular |1068|414|1017|1009|
| Aluminium parallel |898|617|895|896|
| Aluminium perpendicular |1037|624|1037|1037|
| Ring parallel |1019|419|229|982|
| Ring perpendicular |789|513|306|511|
| Steel parallel |3109|583|3107|3107|
| Steel perpendicular |1161|535|1160|1160|

Counts are above-threshold samples, not independent detections. 33,564 measured samples, 19,311 active-window observations. No threshold violations among 10,749 observations with fixed residual >6 sigma; all eight pre-cue RMS values below fixed, zero pre-cue threshold crossings for all four methods. Bounded peak retention 99.94–101.49% at same fixed peak, >100% is baseline bias, not sensitivity. Same source has already applied noncausal smoothing; no end-to-end live result. No independent blank, target pass or ground truth labels, no actual depth/VDI evidence. Parameters selected for this exploratory replay, not optimized on or confirmed by a holdout.

## Counterexample and decision
Synthetic monotonic blank drift, known baseline=0 and sigma=1, 50 Hz, 40 s, no target. Evaluate last 30 s. At slope 0.5 sigma/s, 1399/1500 bounded samples cross threshold, versus 0/1500 unrestricted EMA and 1499/1500 fixed. At 1 sigma/s, bounded and fixed each 1500/1500, EMA 0. This establishes a limitation, not a field false-alarm rate. Do not promote bounded variant to default: a safe anchor refresh requires independent ground-only information. Distinguishing slow target from ground drift is unidentifiable from one scalar residual without additional assumptions. Next: independent background/target masks or complex channels and controlled motion; do not continue tuning the same eight records as if independent.

Reproduce `python ferrodsp_anchor_audit.py STAGE PATH` (checks Git blob). `python -m pytest -q test_ferrodsp_anchor_audit.py test_ferrodsp_target_audit.py test_ferrodsp_background_audit.py` (42 PASS). JSON contains measured JS results and Python synthetic drift counterexample. No change to v138 helpers or C99; prior PASS retained. Official Minelab update page still lists 1.79.0-3.3.4: https://usa.minelab.com/x-terra-pro-software-upgrade . Executable factory image, native ADC, recovery and physical benefit remain BLOCKED. No user action.
