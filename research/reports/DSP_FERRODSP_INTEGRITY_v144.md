> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.144 — evidence integrity and discontinuity accounting

Base v0.143: ZIP CRC PASS (482 entries). PROJECT_RULES retained; GLOBAL_PROJECT_STANDARD.md absent. Active C99 unchanged. No new physical detector evidence.

## Defects reproduced and fixed

Four pinned FerroDSP readers (background, target, anchor, reference regression) checked the Git blob SHA-1 of a bytes snapshot, then reopened the filesystem path using NumPy. A change after the hash could cause a report to claim the pinned digest while analyzing different bytes. Deterministic synthetic regression replaces the content of the source path immediately after read_bytes() and changes the held signal. All four old readers produced changed metrics carrying the original hash. Now NumPy reads io.BytesIO(raw), the exact snapshot checked by the hash, with allow_pickle=False. No additional source read. The v143 session-transfer reader already used this approach and was retained unchanged. Git hash identifies a pinned public blob; this is not signature verification or physical provenance verification.

The v138 target audit reset its previous timestamp to None on a nonfinite sample. Its gap counter then failed to report the interrupted segment when valid observations resumed; v139 inherited that counter. Now the last accepted timestamp is preserved and a pending interruption flag is cleared on resumption. An invalid run and a time jump between the same two accepted observations count as one interruption. Leading/trailing excluded rows do not count as completed internal interruptions; the first accepted row after a gap still skips background adaptation, so residual calculation semantics are unchanged. The previous historical measured replays did not report interruptions in their evaluation windows; original NPZ files were not available for rerunning here. No revised measured results are claimed.

## Tests

`OPENBLAS_NUM_THREADS=1 python -m pytest -q test_ferrodsp_integrity_v144.py test_ferrodsp_background_audit.py test_ferrodsp_target_audit.py test_ferrodsp_anchor_audit.py test_ferrodsp_reference_regression.py test_ferrodsp_session_transfer.py`

- Before changes, new regression suite: 9 FAIL / 2 PASS. All four source-snapshot cases and five gap-accounting cases reproduced defects.
- After changes: 82 PASS (11 new + 71 prior), including four source replacement cases, six invalid-run cases and combined missing timestamp/invalid-run case.
- No C99, firmware, calibration weights or historical result JSON changes. Previous C99 PASS retained; not rerun.

## Research and blocked gates

- Minelab official stock update version remains 1.79.0-3.3.4: https://www.minelab.com/security-vulnerability and https://usa.minelab.com/blog/article/x-terra-pro-software-upgrade. No new executable or recovery evidence.
- New literature lead: 2024 IEEE TGRS, *Multi-Sensor Fusion for Remote Sensing of Metallic and Non-Metallic Object Classification in Complex Soil Environments and at Different Depths*, https://ieeexplore.ieee.org/document/10551277/ (14 objects; MIS and GPR). Public numeric files, raw synchronized I/Q and transferable labels not established from search; not ingested and not evidence of X-Terra performance.
- FerroDSP author project https://neuroandriyanov.com/en/projects/ferrodsp/ still describes synchronized ring measurement. Local attempt to retrieve pinned ring NPZ via raw.githubusercontent.com failed at DNS resolution; no file obtained. Existing external recordings not reprocessed or tuned. No new independent measurement dataset acquired.

Next gate: independently labeled synchronized target/blank/soil data or native passive inventory. Do not promote external compensation or claim improved physical depth/separation/ID. No user action before delivery.
