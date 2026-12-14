> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.110 — spatial latency and frozen filter-bank ablation

Base: v0.109. Same pinned MIS2019 archive, same held-soil axes and v0.92 thresholds. No new calibration, firmware modifications or hardware assumptions. All 1669 HDF5 sweeps / 1,980,347 samples replayed against existing embedded C99; zero sample alarm, first-alarm and sweep-decision mismatches. Position metadata used strictly for retrospective evaluation, never as detector input. Ablation outcomes on the established 1089-sweep subset are descriptive, not independent validation.

## Acquisition reference and results
Van Verre et al., DOI 10.1109/TGRS.2020.2994814, section II.A, describes nominal demodulated output near 120 Hz and 22-bit components sign-extended to 32 bits. The dataset has no verified per-sample time stamps; 120 Hz is an approximate laboratory reference, not a measured sample rate of these files or X-Terra Pro. Symmetric FIR group delays 24/48/96 samples correspond to approximately 200/400/800 ms at 120 Hz. These are not guaranteed threshold-crossing delays.

| Frozen bank | Coins | Coins 10 cm | Other metals | Empty | FIR MAC/sample at full history |
|---|---:|---:|---:|---:|---:|
| 49 |137/225|6/76|117/218|1/174|25|
| 49+97 |203/225|54/76|168/218|4/174|74|
| 49+97+193 |225/225|76/76|218/218|6/174|171|

Full bank first-alarm winning filter lengths: 43/73/109 sweeps (49/97/193), including 73 of 76 deep-coin sweeps won by the longest filter. Among the 203 retained coin alarms with 49+97, extra first-alarm delay relative to full bank has median 0, p95 159.5 and maximum 275 samples; lost alarms excluded from delay summary. Shorter bank cannot make first threshold crossing earlier when scores/thresholds are unchanged. No bank promoted.

For the full bank at the first coin-pass alarm, median 3D tracked path from the winning FIR center index to its output index is 5.56 cm, p95 9.92 cm. Straight-line displacement median 5.29 cm, p95 9.82 cm. These are tracked sensor displacements, not localization errors. Recorded positions may include tracking artifacts and reversals: one first-alarm window has a consecutive 3D step greater than the descriptive 5 cm diagnostic threshold. Extreme path-length values cannot be assumed to be real motion; no exclusion or correction based on the observed results. No known target coordinates to attribute the crossing to the buried object. No sample-rate inference from position.

Peak score/frozen threshold ratios: minimum coin 1.6386; maximum blank 1.1849. These retrospective margins describe the reused dataset only. Do not select a higher operational threshold from these test outcomes. Need independent captures, actual target locations and actual timing to qualify sensitivity or separation.

## Reproduction
`python mis_spatial_audit.py /path/MIS2019.zip --output fresh.json` (requires numpy, h5py, C compiler). `python -m unittest -q test_mis_spatial_audit test_mis_stream test_mis_sample_benchmark`: 30 tests PASS (11 new, 19 existing). No change to DSP C99, input adapter, calibration or device acquisition procedure. Remaining regression results retained for unchanged code. No vendor binaries or source data redistributed.

## Gate
Hardware acquisition and independent site/specimen validation remain blocked. The existing experimental DSP requires long temporal support at its present operating point. Do not infer actual Minelab latency, depth or separation. Next evidence: actual device baseline and timing, target-attributed measurements and verified I/Q access. First connection remains passive with START_XTERRA_INVENTORY.cmd. No new downloads needed.
