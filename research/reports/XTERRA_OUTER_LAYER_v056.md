> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.56 — validated outer layer (2026-11-29)

Input: original X-Terra Pro Windows updater SHA-256 `6b4aa573cf85cd9387e84c8e0a9299c832e22d743a51ebc221fcf4b3b252907d`. Prior v0.55 preserved as historical failed candidate, not current validation. No device, original executable not run or modified.

## Corrections and evidence
- Actual parser 0x121dcc0 assembles the four CRC bytes in big-endian order (0x121de1c–0x121de4a), then compares the zero-init raw CRC at 0x121de79. Reuse `inner_integrity.validate_prefix`; v0.55 candidate's little-endian comparison was incorrect.
- Header input provenance from 0x121b872–0x121b905 and copy blocks 0x121c038, 0x121c059: the challenge hash covers the first 96 bytes, not a discontinuous selection. Inspect actual response generator 0x121d630 and block loop 0x121c760–0x121c972. Correct both defects, no parameter permutation search.
- Exact input experiment: all six metadata CRCs validate on local branch 0, none on branch 1. Both control metadata prefixes also match previously identified parser constants. This independently corroborates the outer-layer interpretation; not full-image validation.
- Full outer transform was evaluated in memory; report only metadata, lengths, entropy, hashes and comparison (no recovered bytes retained). All bodies retain near-maximal entropy. Bluetooth CPUAPP bodies share 967696 of 967723 leading bytes; CPUNET share 263184 of 263192. Control bodies share zero leading bytes, 3136 equal byte positions of 787467. The stable radio bodies independently support a consistent transformation beyond the headers; the tail may be packaging/padding but is not yet explained.
- No validated body CRC, executable architecture, vector table, second-layer cipher or signed-image acceptance. High entropy alone cannot distinguish encryption from compression. Do not label the transformed bodies executable code.

## Validation
`python -m unittest test_xterra_outer_layer test_xterra_local_auth_audit test_inner_integrity test_metadata_trace test_crypto_trace -v`: 30/30 PASS (6 new, 24 existing). Original input `python xterra_outer_layer.py <original.exe> -o xterra_outer_layer_v056.json`: PASS; 6 accepted / 12 including negative branch. Existing v0.55 files retained unchanged for historical reproducibility; new tool is the current validator.

## Next gate
Trace the post-metadata data consumer and inner image structure, establish whether the host transports opaque secondary bytes or decodes them; compare matching radio components only where useful. Do not repeat the solved outer-layer experiments or arbitrary key/ordering sweeps. No patch, write, rollback or physical detection claim. X-Terra Pro only; purchase recommendation independent of modification feasibility.
