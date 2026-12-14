> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.101 — causal phase identification deadline audit

Question: how much of the previous whole-sweep phase-classification result is available at the first frozen detector alarm, or after a fixed additional 8/32/64 samples? No new detector thresholds, no frequency search. MIS2019 original SHA256 verified against v0.92. All 443 metal sweeps evaluated in both held-soil and held-soil+specimen protocols. Each delay and channel count has a separate training-only model (same nearest-centroid rule as v0.99); no labels or future test samples used to select the anchor. FIR output aligned to last input sample, strongest available response up to the deadline. Missing deadline/undefined phase yields no classification, never suppresses detector alarm. Oracle uses entire sweep and is not deployable. Delays in samples, not milliseconds; device sampling rate and processing/UI latency unknown. All 443 sweeps had an alarm and all deadlines were available.

| Additional samples | Held soil: one /443 | Held soil: two /443 | Held soil+specimen: one /443 | Held soil+specimen: two /443 | Held soil+specimen: deep coins one /76 | Deep coins two /76 |
|---|---:|---:|---:|---:|---:|---:|
| 0 |268|265|185|111|33|32|
| 8 |296|315|257|205|40|49|
| 32 |314|355|295|281|50|66|
| 64 |357|365|285|273|39|61|
| Whole sweep (oracle) |383|396|298|280|50|70|

All 1,772 oracle binary decisions and alarm flags match v0.99. 32 affected unit tests PASS, including eight new tests for causal prefixes, future mutation, deadline, coverage, oracle, invalid data and no alarm. No claim of independent validation: repeated measurement of four specimens in same dataset. No position labels used; alarm may occur away from actual object. Offline replay implementation is a causal feature audit, not a new real-time C99 implementation; no device/firmware changes. Two-channel model requires simultaneous channels and is not evidence of X-Terra Pro support. Do not choose an optimal delay using these same test results and call it independently validated. More waiting is not always better; at 64 vs 32 samples held-specimen performance declines. Keep detector alarm independent of classification. No reliable unknown-object classifier qualified for integration. Next: independent multi-object measurement evidence or physical device testing; avoid further tuning this same corpus. 

Replay: `python mis_causal_id.py /path/to/MIS2019.zip --output new_result.json`. Tests: `python -m unittest test_mis_causal_id test_specimen_generalization test_mis_multifrequency_id test_mis_target_id`.
