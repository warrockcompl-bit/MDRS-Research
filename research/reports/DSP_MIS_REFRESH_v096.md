> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.96 — three-sweep calibration refresh (rejected)

Blocker: v0.95 is sensitive to post-calibration drift, with 36 reference sweeps per soil. Keep the existing FIR bank and threshold algorithm. Test whether a subsequent batch of three verified blank sweeps can refresh the existing axis and threshold without redoing the 36-sweep calibration. This is batch refresh, not continuous autonomous adaptation. Chronology and scalar drift are simulated on existing measured MIS2019, not a real temporal sequence.

For each of the same five seeds and each soil, retain 12 axis-fit and 24 threshold calibration sweeps; reserve the next three previously held-out blanks for refresh, and evaluate on the remaining blanks (57 across the three soils per seed) and all 225 coin sweeps. In the contamination arm replace the third refresh sweep with a deterministic random noncoin metal sweep, excluded from evaluation in all arms. Per-sweep signature: major eigenvector of lag-20 I/Q differences, relative to initial axis modulo pi, and log RMS along major eigenvector. Estimate shift by differences of componentwise medians; rotate initial minor axis and scale threshold accordingly. Compare frozen local v0.95 and oracle correction using known synthetic transform. No test-driven threshold changes. Median angle near the wrapping boundary and covariance with nearly equal eigenvalues are additional limitations; the estimator does not distinguish ground variation from hardware drift.

Results (five splits, 57 blank sweeps each, ranges are NOT independent experiments):

| Scenario | Frozen local | Oracle | Clean refresh | Contaminated refresh |
|---|---|---|---|---|
| Nominal | 0–4 | 0–4 | 1–22 | 1–22 |
| +1 deg, x1.2 | 9–21 | 0–4 | 1–22 | 1–22 |
| -1 deg, x0.8 | 0–3 | 0–4 | 1–22 | 1–22 |

Every arm preserved 225/225 coin alarms and 76/76 at 10 cm in each split. Alarms anywhere in a sweep, not localized targets. In seed 495, clean and contaminated refresh both produced 22/23 false alarms in Coop. Clean refresh pooled false alarm counts by seed: 5,2,5,1,22 of 57; contaminated: 10,2,1,8,22. Clean refresh is worse than nominal frozen in four of five splits. Compensation of scalar transform is exact for these recorded cases, but sampling variability defeats the operating-point gate. No evidence of reliable refresh; do not port this variant to C or promote it. C99 stays frozen. No independent test, no actual detector changes, no DSP access. Do not tune again on these same splits to claim generalization. Next: evaluate target localization with independently verified labels if available, or collect new device-specific calibration/target data. For continuous adaptation, require a reliable blank reference or independent calibration observable, not an assumption that all earlier samples are blank.

Replay: `python mis_calibration_refresh.py /path/to/MIS2019.zip --output new-result.json`. Dataset digest checked. Tests: `python -m unittest test_mis_calibration_refresh test_mis_local_calibration test_mis_calibration_stress test_mis_sample_benchmark test_mis_coin_benchmark test_mis_stream` (45 PASS).
