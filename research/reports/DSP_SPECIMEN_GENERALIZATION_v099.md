> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.99 — held-specimen validation and MPT frequency geometry

Purpose: test whether the exploratory v0.98 classifier generalizes beyond known objects, without tuning frequency combinations, features or detector thresholds. Both user-supplied archives verified against frozen hashes (MIS SHA256 and Zenodo published MD5). No firmware changes.

## MIS2019
Same 443 sweeps, four physical specimens (two coins, ball bearing and ring pull). The frozen v0.92 detector and v0.98 feature extraction are unchanged. Nearest available specimen centroid, standardized using training only. Repeat held-soil comparison, then 12 folds holding out both test soil and all sweeps of the test specimen. Test each sweep once in each protocol; no test specimen enters classifier training. Detector calibration uses frozen blank-only axes and limits. All held-soil records exactly match v0.98, including confidence and predictions. All 443 alarm decisions remain positive. This is a stricter retrospective test, not independent acquisition; whole-sweep peak selection remains offline.

| Frequencies | Held soil correct /443 | Held soil + specimen correct /443 | Coins /225 | 10 cm coins /76 | Other /218 | Correct among confident |
|---|---:|---:|---:|---:|---:|---:|
| Single |383|298|169|50|129|154/252|
| Dual |396|280|211|70|69|183/260|
| All five |389|234|204|64|30|191/310|

Dual preserves coin recall but misclassifies 149/218 noncoin sweeps, including 107/110 ring pulls. Confidence does not solve the problem: 67 confident noncoin decisions, out of 71 confident noncoin cases, are wrong. (Counts use true noncoin subset.) Reject promotion as general-purpose ID or discrimination. Keep alarm independent of label. The four specimens cannot establish population accuracy.

## Zenodo MPT
Re-read original measured spectra (16 objects: 12 coins, 4 keys) via v0.90 audit. No transfer of MIS classifier between different physical observables. Interpolated trace phase at factory nominal 5/8/10/15 kHz. Separate illustrative leave-one-object-out nearest-neighbor classification (mean squared circular phase distance, uniform feature weight, no tuning). One frequency 5 kHz: 9/12 coins and 3/4 keys correct. Pair 5/15 kHz: 8/12 coins and 4/4 keys correct. Triple 5/10/15 and all four same aggregate 12/16 correct. Coin/key is shape/category, not material, and the class imbalance and tiny sample preclude broad performance claims.

For 114 coin-involving unordered pairs, independent bounded phase error ±epsilon per object per channel permits overlap of phase uncertainty boxes when all gaps <=2 epsilon. At epsilon=1 deg: 5 kHz 2 possible pairs, 5/15 kHz 0; at epsilon=2 deg: 7 vs 5; at epsilon=5 deg: 17 vs 12. These are conditional geometry calculations, not detector error estimates or real sequential measurements. All four frequencies do not improve worst-case closest gap vs 5/15 on this sample. 8 kHz beach mode is included only as laboratory comparison. No evidence that sequential switching preserves target response or that Multi-IQ is available. No new frequency pair chosen for implementation.

## Gate
FAIL general-purpose classifier generalization; no promotion. Next useful evidence is independently measured physical specimens, preferably paired across frequency and depth, or device capture. Avoid further training on the same four specimens as if independent. C99 detection code unchanged; factory DSP BLOCKED.

Replay: `python specimen_generalization.py /path/MIS2019.zip /path/data.zip --output new.json`. 34 affected tests PASS (`python -m unittest -q test_specimen_generalization test_mis_multifrequency_id test_mis_target_id test_mpt_spectral_audit`). Exact baseline record equality and frozen alarm decisions checked separately. No new hardware/Windows tests.
