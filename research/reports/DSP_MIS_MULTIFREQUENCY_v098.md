> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.98 — simultaneous multi-frequency phase identification

MIS2019 archive SHA256 verified against frozen v0.92; 443 measured sweeps of the same four specimens as v0.97. Compare 4.77 kHz alone, 4.77+12.40 kHz, and all five channels (also 18.12, 28.61, 49.59 kHz). Fixed common time window and FIR selected by the unchanged single-channel alarm. Each channel contributes double-angle phase; identical standardized specimen-centroid classifier and held-soil / held-soil-and-depth protocols as v0.97. No retuning of detection thresholds, no separate peak search per extra channel. Whole-sweep peak selection remains offline and does not establish streaming latency or target localization.

| Mode | Binary correct /443 held soil | Coin correct /225 | Deep coin correct /76 | Noncoin correct /218 | Binary correct /443 held soil+depth | Deep coin /76 held soil+depth |
|---|---:|---:|---:|---:|---:|---:|
| Single |383|189|51|194|372|48|
| Dual |396|211|70|185|403|71|
| All |389|204|64|185|398|72|

All 443 alarm decisions and all single-channel predictions match v0.97 in each protocol. Detection itself is unchanged. Dual-channel gains trade off more noncoins labeled coins on held soil. Five channels do not uniformly outperform two. The fixed exploratory confidence margin = absolute difference of nearest coin/noncoin squared standardized distances divided by their sum; threshold .25, not probability. Held-soil dual: 396/443 confident, 364/396 correct vs 396/443 overall. Held-soil+depth dual: 361/443 confident, 336/361 correct vs 403/443 overall. Uncertain ID must not suppress alarm; margin still allows confident errors. No independent validation: reused previously inspected data, same specimens and instrument, repeated sweeps, no held-out specimens. Frequency pair is an experimental choice, not the exact X-Terra Pro frequencies. Simultaneous MIS channels cannot establish sequential-switch performance, hardware capability or Multi-IQ unlocking. No classifier promoted; unchanged C99 and factory DSP remains BLOCKED.

Replay `python mis_multifrequency_id.py /path/to/MIS2019.zip --output new_result.json`. 8 new +37 affected tests PASS (`python -m unittest test_mis_multifrequency_id test_mis_target_id test_mis_sample_benchmark test_mis_coin_benchmark test_mis_stream`). Next: independent specimens (Zenodo existing measurement spectra are complementary, not time sweeps), per-specimen generalization, or physical capture. Avoid tuning same MIS labels for claims of generalization.
