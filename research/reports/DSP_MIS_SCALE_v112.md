> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.112 — filter scale and sensitivity audit

Base v0.111. No physical detector, firmware change, new vendor DSP evidence or independent validation. Existing C99 and first-connection procedure frozen.

## Method
Replay the 1089 single-channel MIS2019 sweeps using the archived SHA-256 and v0.92 held-soil axes/limits. Compare four fixed reference threshold multipliers (0.8, 1, 1.2, 1.5) as descriptive sensitivity diagnostics, not a threshold selection rule. Test a separate candidate: divide each FIR magnitude by the median peak for that FIR on source-soil fitting blanks, then calibrate the joint maximum on disjoint source-soil calibration blanks at the same 0.02 rank rule. No held-soil samples used for fitting or calibration. For each branch use a fully filled causal filter window. Count whole-sweep threshold crossings, paired decisions and first-alarm delays. No true object coordinates. Repeated use of MIS2019 means exploratory evidence only.

## Results
| Method | Coins | Other metal | Empty | Wood | Rock | Median / max coin first-alarm shift (samples) |
|---|---:|---:|---:|---:|---:|---:|
| Reference x0.8 |225/225|218/218|40/174|54/248|61/224|-5 / 0|
| Reference x1 |225/225|218/218|6/174|8/248|10/224|0 / 0|
| Reference x1.2 |225/225|217/218|0/174|0/248|2/224|4 / 516|
| Reference x1.5 |225/225|210/218|0/174|0/248|0/224|10 / 530|
| Per-filter scale |225/225|218/218|10/174|9/248|16/224|0 / 504|

All variants retain 76/76 deep-coin sweep alarms. Candidate normalization increases false alarms, all ten on UnCoop, and delays 72 coin first alarms. Reject. x1.2 delays 223 of 225 coins and loses one other-metal alarm. Do not promote any threshold based on reused evaluation data. The exact nominal one-sided 95% upper binomial bound for 6/174 is 6.69%, and for 0/174 is 1.71%; even zero in 50 Rocky sweeps has an upper bound of 5.82%. These intervals assume independent identically distributed observations, not established for repeated sweeps and shared training folds. Paired exact tests are descriptive, without multiplicity correction; no independent performance claim.

## Verification
Command: `python mis_scale_audit.py MIS2019.zip --output mis_scale_v112.json` (requires NumPy, h5py, SciPy). `python -m unittest test_mis_scale_audit test_mis_sample_benchmark test_mis_coin_benchmark test_mis_prefix_audit`: 37/37 PASS, ten new. Reproduced reference counts in all five main categories. 5,445 sweep/method evaluations. Raw datasets not redistributed. Independent validation and actual detector data remain the highest priority. Stop tuning on MIS2019 without new evidence. A bounded search for independent compatible I/Q traces yielded previously used MIS2019 and MPT data and other sensor types; no verified new suitable raw dataset. See existing XTERRA_FIRST_CONNECTION_v083.md and XTERRA_MEASUREMENT_GATE_v085.md for device and field procedures.
