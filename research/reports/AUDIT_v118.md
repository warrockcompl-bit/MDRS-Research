> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.118 — cross-cutting integration and reproducibility audit
Base: MDRS-v0.117.zip. Scope: active PCM24 C99/Python integration, paired field validation, project-wide automated regression and hardware evidence provenance. PROJECT_RULES.md applies; no original firmware or physical detector modified. Historical results remain research evidence, not product qualification.

## Corrected defects
1. `xr_pipeline_push` and `xr_push` left prior block output visible on WAIT/STALE/GAP/ERROR; `mis_input_push` left old output on invalid state. Clear non-null results for these integration APIs. Return status remains authoritative; a zero score on WAIT is not evidence of absent metal. The low-level `mis_push` intentionally preserves output on rejected input (existing tested contract), unchanged.
2. Accepted corrupt or saturated raw ADC frame reset downstream DSP only after block completion for direct pipeline calls. Move immediate reset into `xr_pipeline_push`, preserving gap handling and the rule that stale frames cannot mutate history. PCM ingress uses the common implementation. Bad block remains invalid until completion. No changes to FIR, gain, calibration or thresholds. State layouts unchanged.
3. Mono replay did not verify that the source remained unchanged; stereo checked size only. Both now check file identity, size, modification/change timestamps and consumed byte count before publication. Same-size edits or replacement detected under normal filesystem metadata semantics. This is not a transactional snapshot or protection against malicious concurrent modification; use immutable captures. Hard-link publication still requires a compatible filesystem (e.g. NTFS); no output overwrite.
4. Python mono replay accepted boolean channel indices and the reference demodulator accepted floors below the C minimum of 1e-9. Align validation. No change to valid configurations.
5. Field plan allowed ambiguous duplicate JSON keys, boolean schema, non-integer binomial counts, and incomplete optional CSV fields. Reject these without changing confidence-bound math or measurement thresholds. Plans still cannot establish true independence or physical target localization.
6. Reproducibility: pinned dependencies from actual Python 3.13.5 Linux test environment, standalone ARM compile/link checker, single current checkpoint at README top. Previous README entries retained as history, not active instructions.

## Verification
- Base ZIP CRC PASS; 371 files. Full baseline: 579 tests / 81 subtests passed.
- Post-change full suite: `python -m pytest -q`: 588 tests / 83 subtests passed (9 new tests). Affected Clang repeat: 42 tests / 2 subtests passed (`XR_CC=clang CC=clang python -m pytest -q test_audit_v118.py test_xterra_ref_pipeline.py test_xterra_ref_stream.py test_xterra_pcm_ingress.py test_mis_arm.py`).
- Cortex-M7 relocatable build: `python verify_arm_pipeline.py`; 5 source objects, no unresolved symbols, GNU size text total 4916 bytes. No device execution, stack/timing or final firmware link tested.
- `python mis_input_audit.py /path/to/MIS2019.zip --output /new/path/result.json`: 1669 sweeps, 1,980,347 samples, 0 bitwise score mismatches, 0 alarm mismatches, 0 nominal status mismatches, 1669 injected gap trials, 0 contract failures. Existing MIS calibration is not valid for Minelab. This replay exercises the baseband input adapter, not the physical PCM1860 or RF path.
- All 25 original photo hashes verified against evidence_v114/manifest.json. Does not prove the photographed PCB matches the user's own hardware revision. Keep v114 hardware claims at photographic confidence; J702/J703 pin functions remain unknown.
- No Windows/PowerShell runtime or detector available. No repeat of historical binary scans. No new independent data, native capture or factory executable recovered. Audit is targeted; not a proof that every historical research script is defect-free.

## Next gate
Do not spend another release on hypothetical filtering without new evidence. First connection: START_XTERRA_INVENTORY.cmd, read-only PnP enumeration, no update/reset/disassembly. Send JSON only. Native rate, channel function, actual ADC configuration, recovery procedure and accessible executable remain blockers. Keep default DSP frozen pending independent validation.
