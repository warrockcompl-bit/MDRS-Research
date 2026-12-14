> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.125 — causal ID sensitivity to calibration errors

Base v0.124. PROJECT_RULES.md read; no GLOBAL_PROJECT_STANDARD.md present. No physical device available; user will notify. No production DSP changes, new hardware evidence or independent dataset. MIS2019 source SHA-256 checked against v0.92 and v0.101. Do not tune further on this corpus as if external validation.

## Method
443 measured sweeps of four specimens. Frozen v0.92 alarm and v0.101 causal anchor at first alarm +32 samples. Models trained on nominal source-soil samples; evaluate on held soil and separately held soil plus held specimen. Recompute alarm and anchor from perturbed test signal; no future test samples enter feature extraction. Use existing single/dual channel double-angle features, standardized nearest available specimen centroid and existing margin 0.25 (distance separation, not calibrated probability). 16 predefined engineering scenarios: nominal, constant +/-0.5/1/2/5 degrees, linear 0 to +/-5 degrees, common gain 0.8/1.2, unequal I/Q gain (I x1.05, Q x0.95), joint +1 degree / gain 1.1 / same imbalance, and second-channel-only +5 degrees. Drift slope defined by recorded sweep length for injection only, not a runtime estimator. Test only; no calibration fitting to altered data. 28,352 decisions across both protocols and both channel counts, not independent observations. Nominal prediction, first alarm and anchor agree with all 1,772 existing v0.101 records at deadline 32. Second-channel-only offset leaves single-channel results unchanged, as expected. No claim of sequential switching, device error magnitude, actual target position or native Target ID.

## Results: held soil and specimen
| Condition | Single correct /443 | Dual correct /443 | Dual deep coin correct /76 | Dual confident wrong | Dual confident total |
|---|---:|---:|---:|---:|---:|
| nominal |295|281|66|107|263|
| -0.5 deg |292|278|61|113|--|
| -1 deg |293|278|59|116|--|
| -2 deg |293|276|54|120|--|
| -5 deg |274|228|32|158|296|
| +5 deg |247|256|65|56|123|
| gain 0.8 |303|288|64|105|261|
| I/Q imbalance |294|287|68|103|--|
| joint |279|267|65|102|250|

All 225 coin sweeps alarm in all scenarios. Gain 0.8 loses two other-metal sweep alarms; no other condition loses alarms among the 443. At -5 degrees the time of chosen anchor changes in 359/443 sweeps and absolute maximum first-alarm shift is 740 samples. These shifts are not physical localization errors; the selected alarm may be away from the object. At +5 degrees dual confident-wrong count falls partly because coverage collapses (123 vs 263 confident); not evidence of improvement. Nominal dual classifier already mislabels 129/218 other-metal sweeps as coins, and 33/225 coins as other. No promotion; keep alarms independent of classification. Numbers of confident decisions omitted in table are present in JSON.

## Verification
`python mis_id_drift_audit.py /path/MIS2019.zip --output fresh-id-drift.json`
`python -m pytest -q test_mis_id_drift_v125.py test_mis_causal_id.py test_mis_multifrequency_id.py test_specimen_generalization.py test_mis_target_id.py test_mis_overlap_phase_v124.py` — 54 PASS, 10 new. Existing production code, thresholds, Windows inventory and prior ARM results unchanged. No device write or firmware modification. Raw datasets not redistributed. Native capture, factory DSP and verified recovery remain BLOCKED. Next: independent specimen/ground evidence or actual device capture; no more tuning of these four specimens. No user action needed before delivery.
