> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.140 — frozen multivariate reference correction

Base v0.139 ZIP CRC PASS. PROJECT_RULES retained; GLOBAL_PROJECT_STANDARD absent. No device, firmware or C99 changes. Stop tuning scalar EMA on the same eight RX recordings. Test whether a frozen, two-coordinate witness can remove background variation without an adaptive scalar anchor.

## Method and measured result
Same pinned FerroDSP 60 s background as v137, NOT new independent acquisition. All 10 NPZ entries passed CRC on this replay. Git blob `ff4b2942ab44f7291ddd74688f5311165bc061c2` (verified in v137). Use 432 valid frames before 5 s for calibration; hold later 5393 valid frames untouched. Features are natural log magnitude and phase (radians), locally centered; exclude invalid/timing/phase-step frames. Fixed comparison: raw, unit subtraction of matching TX16 coordinate (complex normalization in log-polar coordinates), standardized two-coordinate ridge regression with lambda=.1 fixed before evaluation. Fit only background training frames; no adaptation, no interpolation, no target labels. Amplitude metrics expressed as 100*log ratio, not exact percent change.

| Feature | Raw held RMS | Unit TX16 held RMS | Ridge held RMS |
|---|---:|---:|---:|
| RX0 log magnitude | .00646845 | .00505309 | .00992412 |
| RX0 phase (deg) | .00247098 | .00271423 | .00593526 |
| RX1 log magnitude | .00983759 | .00840418 | .02110575 |
| RX1 phase (deg) | .00337689 | .00203381 | .00146763 |
| TX17 log magnitude | .00494950 | .00355648 | .00464668 |
| TX17 phase (deg) | .00361283 | .00206573 | .00287533 |

Ridge improves all six training RMS relative to raw but only three held RMS; RX0 phase +140%, RX1 log magnitude +115%. RX1 phase improves 56.5% vs raw and held max falls from .009394 to .007502 degrees. No evidence of generalization to a new session or target. Do not select RX1 after seeing held results and call it validated. No algorithm promoted. Full held p95/max, calibration RMS, coefficients and pinned provenance in `ferrodsp_reference_v140.json`. Measured numerical replay executed in JavaScript with CRC verification; local Python implementation qualified by synthetic tests only. Full synchronized ring NPZ content API still returns empty; blob API returns UnicodeDecodeError, raw GitHub DNS unavailable. No source binaries in ZIP.

## Reference contamination and mathematical limit
From eight additional TX rows of the author's optical-summary.json (blob 63fa093b67b2c0def5ce9cdf63f29535461a6cbc), absolute extrema in the operator active windows are 10.26–28.82 times published background phase noise and 20.35–92.36 times background amplitude-ratio noise. They are derived offline summaries, not raw samples or verified target timings. RX and TX recorded separately; these extrema do not establish that TX16 itself responds to a target, nor distinguish target coupling from other disturbances. They do refute assuming all TX pair observables are constant during trials.

For a linear frozen correction r=y-W^T x, target increments in the local feature chart obey Delta r=Delta y-W^T Delta x. If an independent bound ||Delta x||<=epsilon exists, target subtraction in output j is bounded by epsilon*||w_j||. A target with Delta y=W^T Delta x can disappear entirely. Synthetic tests reproduce exact cancellation, unchanged target with target-free witness, and regression failure when coupling changes sign. No independently established epsilon for X-Terra Pro; no claim of target preservation. A reference channel needs physical confirmation and held target/blank passes before deployment.

## Additional source screening
Zenodo 19100554, published 2026-03-18 (https://zenodo.org/records/19100554), includes handheld CTX3030 and other detector field outputs; not established as synchronous complex raw I/Q. Catalog lists spreadsheet data for handheld surveys. Not downloaded, not counted as DSP validation, and not a match for exact X-Terra Pro. Existing MIS2019 results not repeated.

## Verification and next gate
`OPENBLAS_NUM_THREADS=1 python -m pytest -q test_ferrodsp_reference_regression.py test_ferrodsp_background_audit.py test_ferrodsp_target_audit.py test_ferrodsp_anchor_audit.py`: 59 PASS (17 new, 42 prior). `python ferrodsp_reference_regression.py transport-background.npz` reproduces candidate with pinned Git blob; phase chart uses local circular centering (equivalent for this small non-wrapping calibration). No need to repeat unchanged C99 tests. Next: acquire new actual independent ground and target data with synchronized channels; do not retune same background and claim a holdout. Factory executable, native ADC, recovery and physical performance remain BLOCKED. No user action before delivery.
