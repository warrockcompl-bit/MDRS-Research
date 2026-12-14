> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.94 — frozen calibration sensitivity on MIS2019

Concrete blocker: transferable I/Q calibration. v0.93 C implementation is unchanged. The nominal v0.92 axes and thresholds were estimated from the other two soils, not the held-out soil. Phase/gain perturbations are prescribed engineering stress cases, not measured Minelab errors. Same 1089 selected real sweeps as v0.92; no new independent acquisition. 21 scenarios (22,869 evaluations); no fitting or selection of a replacement threshold. Hash of MIS2019 checked against v0.92. Linear filtering commutes with projection; evaluate signed complex responses for the same valid windows then take max absolute projected response. Baseline reproduced for every group/soil and coin depth.

| Phase error | Gain | Coin alarms | Empty alarms | UnCoop empty alarms |
|---:|---:|---:|---:|---:|
| 0° | 1 | 225/225 | 6/174 | 6/62 |
| -0.25° | 1 | 225/225 | 9/174 | 9/62 |
| +0.25° | 1 | 225/225 | 9/174 | 9/62 |
| -1° | 1 | 225/225 | 20/174 | 19/62 |
| +1° | 1 | 225/225 | 14/174 | 13/62 |
| -5° | 1 | 225/225 | 108/174 | 61/62 |
| +5° | 1 | 225/225 | 111/174 | 61/62 |
| 0° | 0.8 | 225/225 | 0/174 | 0/62 |
| 0° | 1.2 | 225/225 | 29/174 | 24/62 |
| -1° | 1.2 | 225/225 | 56/174 | 41/62 |
| +1° | 1.2 | 225/225 | 42/174 | 36/62 |

Interpretation: small phase errors leak a large ground component into the projected channel. A scalar gain change is mathematically equivalent to inversely changing the threshold, not evidence for an improved algorithm. Do not select 0.8 gain based on these reused test data. Even nominal difficult-soil result fails the 5% per-soil gate. Need independently acquired calibration/validation sweeps and actual device I/Q amplitude/phase conventions before porting. No target localization, phase accuracy requirement for Minelab, hardware performance, or firmware-access claim. Threshold crossing alone does not prove detection at target position. Stress is global constant phase/gain only, not time-varying drift or nonlinear receiver distortions. Counts are descriptive, not independent trials across scenarios.

Reproduce: `python mis_calibration_stress.py /path/MIS2019.zip --output new.json`; `python -m unittest -q test_mis_calibration_stress test_mis_sample_benchmark test_mis_stream`. 7 new and 19 related tests passed (26 total). Data not redistributed. Next: independent acquisitions or recorded actual I/Q, no further choosing thresholds on these test sweeps. Device remains unmodified.
