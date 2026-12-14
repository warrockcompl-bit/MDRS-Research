> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.138 — measured target preservation, external FerroDSP

Base v0.137 CRC PASS. PROJECT_RULES retained, GLOBAL_PROJECT_STANDARD absent. No device access or default C99 modification.

## Evidence
Pinned commit 907ac32dc9f1a54ebd4ebbeb8007841bf90f1b5a: https://github.com/neuroandriyanov/FerroDsp/tree/907ac32dc9f1a54ebd4ebbeb8007841bf90f1b5a/docs/measurements/2026-11-10_11 . Eight RX `*-features.npz` objects acquired via GitHub file API, 1,871,371 bytes, nine members each decompressed and CRC checked (72 members). Blob identifiers supplied by API are recorded; independent full-blob hash not recomputed this iteration. 33,564 samples total, 19,311 active-window observations. Source `optical-summary.json` and `build_report.py` establish processing and operator timing. RX/TX passes were separate; cannot reconstruct simultaneous RX/TX. Published phase is already offline-smoothed (Hann demodulation, five-sample median and bidirectional 3 Hz LP for inspection), not a native live input. Active interval is operator cue/reply, not individually labeled target passes. Approximate distances: 200 mm foil/ring, 400 mm steel. No soil depth or material classification qualification.

Full synchronous ring session `20261111-211036-c74238fe.npz` API returned zero content (blob 6b248d444ca4a666d47eb4ea91b3605f1cb623aa); source metadata alone reports 6715 I/Q sets, 6681 valid, 905 complete observations; physical camera/audio delay not calibrated. No replay of that session. Local raw GitHub fetch DNS failure; source binaries not bundled. Actual features processed in JS, Python replay implementation tested synthetically only.

## Frozen illustrative comparison
Compare fixed median baseline, unrestricted EMA, and gated EMA (tau 2 s, update only for residual <= five robust sigma; MAD scale 1.4826, floor 1e-6 degree). Per recording 500 source base-mask samples fit baseline and scale; start tracking two seconds before cue, evaluate 100 pre-cue samples and source active mask. Output residual before update; skip first update after timestamp gap/nonfinite sample, retain prior state, no interpolation. All eight had zero observed timestamp gaps in replay. This is a causal state update on noncausally processed features; not real-time end-to-end. Peak retention compares each method at the same fixed-baseline maximum-absolute residual timestamp, not independent ground-truth event. Gate exceedance count is a duration proxy, not detections or false alarms. No claim of optimal parameters.

| RX stage | Unrestricted EMA peak retention | Gated peak retention | Fixed/EMA/gated active samples above gate |
|---|---:|---:|---:|
| Copper parallel |97.89%|102.89%|2491/483/1368|
| Copper perpendicular |91.83%|103.28%|1068/414/1017|
| Aluminium parallel |95.38%|100.39%|898/617/895|
| Aluminium perpendicular |93.90%|100.01%|1037/624/1037|
| Ring parallel |86.59%|100.55%|1019/419/229|
| Ring perpendicular |90.04%|101.69%|789/513/306|
| Steel parallel |92.62%|100.07%|3109/583/3107|
| Steel perpendicular |87.54%|99.94%|1161/535/1160|

Pre-cue RMS decreased for both trackers in all eight, but no method crossed threshold on any of the 800 pre-cue samples; not an independent blank dataset. Unrestricted EMA attenuates peaks by 2.11–13.41%. Gate preserves peak magnitude (99.94–103.28%) but can still absorb subthreshold target tails: ring exceedance counts fall by 77.53%/61.22%. Values >100% are baseline bias, not increased physical sensitivity. Totals 11572/4188/9119 active threshold-exceeding observations; repeated correlated samples cannot be treated as independent trials. All fixed-baseline largest absolute peaks are negative, including steel; sign-only discrimination unsupported in this dataset. No promotion of either tracker: preservation of maximum alone is insufficient. No proof of depth, separation or ground compensation.

## Reproducibility
`ferrodsp_target_v138.json` records measured numerical summaries. `python ferrodsp_target_audit.py STAGE PATH` replays a pinned source file (validates Git blob, NumPy allow_pickle=False). Stage URLs and hashes in module. Tests: `OPENBLAS_NUM_THREADS=1 python -m pytest -q test_ferrodsp_target_audit.py test_ferrodsp_background_audit.py` 22 PASS (12 new, 10 existing); no device or actual Python source replay. Prior C99 qualification retained.

Next gate: acquire smaller synchronous target derivatives or full ring session via approved file transport, then evaluate complex RX features against independently labeled target passes and independent blank data. Without those, no tuning on these eight runs or promotion to live DSP. Factory executable, native ADC, recovery and physical improvements remain BLOCKED. No user action.
