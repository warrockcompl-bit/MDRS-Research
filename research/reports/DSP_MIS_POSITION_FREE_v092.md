> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.92 — position-independent measured sweep benchmark

New material: the existing user-provided MIS2019 archive, extending v0.91 from 399 to 1089 whole sweeps (225 coins, 174 Empty, 248 WoodM/WoodS, 224 Rock1/Rock2, 218 RingPull/BallBearing). Only 4.77 kHz complex samples in stored order; no position or time metadata read by the module. Other categories not evaluated. Source fingerprint in JSON, identical archive as v0.91. No data redistributed. Not Minelab measurements.

## Protocol
Exploratory reused dataset; fixed sample-index Gaussian FIR bank sigma 8/16/32 (49/97/193 taps), zero DC/linear response, normalized energy. No physical distance or sample rate assumed. A valid window can be implemented as trailing FIR, reported at its last sample; maximum across a complete sweep is a pass-level metric, not a real-time event detector or localization. Compare raw complex magnitude, quiet-axis projection (smallest eigenvector of covariance of 20-sample differences), and projected adaptive attenuation using RMS of 128 preceding FIR outputs whose windows do not overlap the current window. Floor is median of fit-blank sweep RMS; no gain above unity, fixed startup until enough history. Three leave-one-soil-out folds, separate model fit and threshold calibration with alternating sorted Empty sweeps in each source soil/depth group as in v0.91. Both nominal calibration alpha=.05 and stricter .02 are reported for every method. Thresholds based on rank only; no held soil data or targets in fitting or threshold estimation. Reuse of dataset across versions and thresholds is exploratory, no independent confirmation or guarantee. Repeated passes may be correlated. Wood/rock labels are challenging background categories, not verified metal-free materials. Other metal alarms are not coin classification.

| Method / nominal alpha | Coins | 10cm coins | Empty | Wood | Rock | Other metal |
|---|---:|---:|---:|---:|---:|---:|
| Raw .05 |113/225|14/76|39/174|39/248|39/224|109/218|
| Projected .05 |225/225|76/76|11/174|12/248|15/224|218/218|
| Adaptive .05 |225/225|76/76|15/174|21/248|23/224|217/218|
| Raw .02 |112/225|14/76|39/174|37/248|33/224|104/218|
| Projected .02 |225/225|76/76|6/174|8/248|10/224|218/218|
| Adaptive .02 |225/225|76/76|10/174|7/248|10/224|211/218|

Projected .02 empty alarms by soil: Coop 0/62, Rocky 0/50, UnCoop 6/62 (9.68%). Pooled 3.45%, but per-soil <=5% gate FAIL. Strict calibration uses near-maximum calibration score; not a guaranteed out-of-distribution false-alarm rate. Projection retains all coin-pass alarms without position metadata, not proof of actual target localization. Compared with v0.91 (13/174 pooled at .05), fixed projection .05 has 11/174; stricter .02 6/174. These are different operating points and kernels, not a matched-threshold improvement claim. Adaptive candidate rejected (worse empty performance and other-metal sensitivity at .02). No further threshold optimization on these same folds. Next gate: independent acquisition or session-separated evidence, target localization if supported by metadata, hardware-compatible sample rate and signal access; no deployment. Direct FIR projected bank requires 339 real multiply-accumulates per sample (49+97+193), excluding overhead; shared 193-sample float32 buffer is 772 bytes, coefficients 1356 bytes if uncompressed; no MCU timing measured. DSP access remains BLOCKED.

## Reproduce
Python >=3.11, NumPy, h5py. `python mis_sample_benchmark.py /path/MIS2019.zip --output new.json` (new path). `python -m unittest -q test_mis_sample_benchmark test_mis_coin_benchmark` — 18/18 PASS after correcting guard test boundary (last nonoverlapping window begins at i-width). No original sources changed. No unchanged full regression.
