> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.97 — single-channel object identification (exploratory)

Objective: distinguish two coin specimens (10Cent, 1Euro) from two noncoin metal specimens (BallBearing, RingPull), without positions, using the frozen v0.92 4.77 kHz projected bank and its .02 thresholds. 443 measured sweeps, 225 coin and 218 noncoin. No new thresholds or tuning on test outcomes. MIS2019 SHA256 verified. No exact object-coordinate labels found in the HDF5 schema; do not claim localization accuracy from peak position. The published study describes the objects buried at the end of lanes and position tracking, but does not supply a per-sweep object-coordinate ground truth in the inspected archive (Van Verre et al., dataset DOI 10.21227/dr68-9t61, IEEE document 9112348). 

Features: select largest absolute projected response across frozen FIR bank and whole sweep; use original complex FIR response there. Compare log projected amplitude, double-angle phase unit vector, energy-weighted double-angle over up to 9 adjacent responses, and combined log amplitude plus pooled phase. Double-angle handles lobe polarity but loses 180-degree phase distinction. Standardized nearest centroid per exact specimen, fitted on training sweeps only. No future-sample independence claimed: peak selection and pooling are offline. Training uses other soils; stricter classification stress also excludes the tested depth from labeled classifier training (frozen blank-only detector calibration may use that depth in other soils). No claims of independent validation: same four objects and instrument, previously explored dataset, repeated sweeps not independent specimens. Each protocol evaluates every selected sweep once; no detector misses in these four classes. Negative classes like blanks/wood/rock are not included in classifier metrics.

| Mode | Correct binary /443, held soil | Correct binary /443, held soil+depth | Correct exact specimen /443, held soil | Exact, held soil+depth |
|---|---:|---:|---:|---:|
| Amplitude |249|250|155|156|
| Peak phase |383|372|261|239|
| Pooled phase |383|372|262|238|
| Combined |340|335|240|229|

Peak phase held-soil: coins retained 189/225, noncoins correctly rejected 194/218. At 10 cm only 51/76 coins retained; held soil+depth 48/76. At flush, held soil 76/76 coins and 72/72 noncoins correctly classified. Adding amplitude or pooling phase does not establish a benefit. Do not use this classifier as a dig/no-dig gate: it rejects genuine coins. A false classification is not a failure of the existing detection alarm. The classification is not Minelab Target ID, discrimination of all metals, generalization to unfamiliar coins, or proof of ID stability. No embedded port, firmware modification, or DSP access. Next: independent specimen data and target-localization ground truth or physical device measurements; don't tune on these same labels to claim external performance.

Replay: `python mis_target_id.py /path/to/MIS2019.zip --output result.json` (new output path). Tests: `python -m unittest test_mis_target_id test_mis_sample_benchmark test_mis_coin_benchmark test_mis_stream` (37 PASS, 10 new). Existing C99 unchanged.
