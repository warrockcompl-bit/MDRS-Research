> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.143 — new external blank session, cross-session coefficient transfer
Base v0.142 ZIP CRC PASS. PROJECT_RULES retained; GLOBAL_PROJECT_STANDARD absent. No device/firmware or active C99 change.

## Evidence and result
New recording, not the v137/v140 60 s blank. Author's lab-sessions.json identifies `20261111-210151-e0286216` as a technical recording without target material. Same external prototype and lab campaign, not independent hardware or soil. Pinned commit 907ac32dc9f1a54ebd4ebbeb8007841bf90f1b5a; source `docs/measurements/2026-11-10_11/data/20261111-210151-e0286216.npz`, reported Git blob 2fcef8575d5280d59a2e642f6b5cb208a0547916, 845081 bytes. All 40 decompressed member CRCs verified in JS. Full synchronized target NPZ remains unavailable (raw URL retrieval failed). No source binary transferred to local runtime. Original WAV and native ADC unavailable.

3078 I/Q sets, 3061 valid, all timestamp/phase masks true, one gap of .179939771 s between eligible frames; no interpolation. Use first 5 s (500 sets) only for local origin and optional local comparison fit. Hold 2561 later eligible sets untouched. Transfer the v140 weights unchanged, compare raw, unit TX16, transferred ridge and local ridge at fixed lambda=.1. Feature units: log magnitude times 100 (not literal percent) or phase degrees. No parameter selection on held frames. Full RMS/p95/max and local weights in JSON.

| Feature | Raw RMS | Unit TX16 | Frozen v140 | Local ridge |
|---|---:|---:|---:|---:|
| RX0 log magnitude | .002775646 | .002605846 | .002451874 | .002350370 |
| RX0 phase | .001484338 | .001534437 | .002313906 | .001324252 |
| RX1 log magnitude | .002726571 | .002395789 | .005216137 | .002372824 |
| RX1 phase | .001609368 | .001866619 | .001625946 | .001545437 |
| TX17 log magnitude | .002162150 | .001744271 | .001995192 | .001335744 |
| TX17 phase | .000928345 | .002119293 | .001108647 | .000756073 |

Frozen v140 worsens four of six RMS features despite resetting local origin; local ridge improves all six RMS but RX1 phase peak is slightly higher than raw. Reference amplitude-phase correlation changes from -.06546 to -.34828, and local coefficients differ (e.g. RX1 log amplitude phase coefficient +1.637 to -.170). Neither fixed transfer nor locally calibrated correction has established target preservation, variable ground compensation, or detector sensitivity. No promotion. This is a new recording from same setup, not an independent device or a replicated experimental campaign.

## Reproduction
`python ferrodsp_session_transfer.py PATH_TO_PINNED_NPZ` verifies Git blob using immutable bytes then loads without pickle, uses v140 coefficients as recorded in JSON. Actual measured replay in JS, all 40 CRCs verified; Python helper not executed on original NPZ. Synthetic tests exercise wrapped phase, separation of fit/held, masks and gaps, invalid timestamps/coefficients, zero correction and blob mismatch. `OPENBLAS_NUM_THREADS=1 python -m pytest -q test_ferrodsp_session_transfer.py test_ferrodsp_reference_regression.py test_ferrodsp_background_audit.py`: 39 PASS (12 new, 27 prior). No repeat of unchanged C99 or MIS2019 tests.

## Bounded source review
Official MUU still lists stock upgrade path https://usa.minelab.com/x-terra-pro-software-upgrade and version 1.79.0-3.3.4 at https://www.minelab.com/security-vulnerability. ST STM32H725/735 documentation index lists RM0468 and ES0491 rev9 https://www.st.com/en/microcontrollers-microprocessors/stm32h725-735/documentation.html. TI PCM1860 product documentation confirms hardware control https://www.ti.com/product/PCM1860. Existing v114/v117 already cover main hardware constraints, no new native hardware evidence. No new executable recovered.

## Next gate
Do not tune on two blank recordings or promote coefficients without target preservation. New synchronized target/ground recordings or actual first inventory are necessary for further validation. Firmware, native ADC and verified recovery remain blocked. No user action before delivery.
