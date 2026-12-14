> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.127 — causal reference refresh and explicit calibration acceptance

Base v0.126, PROJECT_RULES.md reviewed; GLOBAL_PROJECT_STANDARD.md absent. Device not available; user will notify. No production C DSP, firmware, thresholds or earlier reports changed. No hardware evidence obtained.

## Concrete gaps and mitigation
The v0.126 `validate` is descriptive, not an acceptance gate: a valid reference whose corrected output drops below the phase floor is excluded, so the remaining phase error may look excellent. Also a well-conditioned receiver matrix may have very low absolute gain, amplifying receiver noise upon inversion. Existing API and reports preserved. `iq_calibration_guard.py` adds explicit, separately configured acceptance criteria: sufficient eligible held-reference samples, zero collapsed eligible samples, max absolute phase error, relative RMS over all references, and maximum inverse singular value gain. No automatic physical acceptance thresholds. Reference independence and truth of labels are caller responsibilities.

`Session` applies only a previously accepted calibration, expires it by monotonic elapsed time, rejects out-of-order timestamps, invalidates upon a failed refresh or invalid measured data, and returns None without an active calibration. No interpolation using future samples. Time denotes completion of reference acquisition, not its start. Does not infer drift from target/soil data. No guarantee of accuracy between references; no real reference interface established. This is an experimental research API, not part of production pipeline.

## Synthetic benchmark
`iq_drift_bench.py`: 40 synthetic receivers per rate, 120 realizations total, 60 s each, 4 Hz target observation (8 distinct complex target values per observation), 64 fitting and 24 separate held-reference values at each scheduled refresh. Rotating receiver, unequal gain, offset, random walk (0.03 degree per sqrt second), independent per-component noise SD 0.0002. Same measured arrays for all schedules. Reference acquisition assumed instantaneous; no simulated downtime or real-world drift rate claim. Guard limits illustrative: amplitude floor .01, held max phase 1 degree, relative RMS .02, inverse gain 4, max age equal to period. All 10,080 scheduled refreshes accepted and all 115,680 refresh-policy target observations available. Static baseline has 28,920 observations. All target error statistics use maximum across the 8 values at each observation.

| Drift deg/s | Static max deg | Refresh 30s | 10s | 5s | 1s |
|---:|---:|---:|---:|---:|---:|
| .05 | 3.678 | 2.021 | .911 | .541 | .327 |
| .5 | 30.465 | 15.257 | 5.180 | 2.702 | .671 |
| 2 | 120.535 | 59.980 | 19.914 | 9.839 | 1.762 |

A 1-degree held-reference limit does not guarantee target error <=1 degree between refreshes. A physical pilot, timing, SNR, reference independence, and real drift measurements are prerequisites to selecting a policy. Rejected/corrupt reference behavior tested separately (100 refreshes including 33 collapsed batches). No use of MIS2019 to select parameters. No independent data or factory executable found in this iteration (not a new internet search).

## Verification
98 affected pytest cases PASS (13 new). Reproduced `iq_drift_v127.json` byte-for-byte on this host. `OPENBLAS_NUM_THREADS=1 python -m pytest -q test_iq_calibration_guard.py test_iq_calibration_v126.py test_mis_causal_id.py test_mis_id_drift_v125.py test_mis_multifrequency_id.py test_specimen_generalization.py test_mis_target_id.py test_mis_overlap_phase_v124.py test_mis_joint_audit.py`. `OPENBLAS_NUM_THREADS=1 python iq_drift_bench.py --output fresh-drift.json`. No need to rerun unaffected ARM or MIS replay for experimental-only additions. Native capture, factory DSP, and verified recovery remain BLOCKED. No user action before device delivery.
