> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.121 — qualification feasibility before data collection
Base v0.120, 381 files, ZIP CRC PASS. PROJECT_RULES.md unchanged. No new detector, firmware executable or native I/Q data. Existing DSP, calibration, first-connection Windows collector and historical test results remain unchanged.

## Practical issue
The v0.120 example is explicitly a pilot, not a final qualification plan. Running its 60 pairs as a formal acceptance test cannot produce PASS, even with ideal observations. The new offline preflight computes mathematically optimistic bounds for the exact endpoints and simultaneous confidence allocation already used by the qualification gate. It prevents wasted acquisition under an impossible plan. It also reports the noninferiority bound in the no-discordance case, which is useful when the reference already performs well. It is not a sample-size/power recommendation: actual trials depend on expected discordance rates, variability, independence, depth/geometry and effect size. An ideal result assumes the candidate makes every correct call and, for improvement endpoints, the baseline makes every incorrect call. Do not treat a feasible plan as a successful detector test.

## Implementation
- `field_validation.py`: extracted shared `validate_plan` and `bound_count` functions; existing qualification logic and confidence thresholds unchanged.
- `field_preflight.py`: read-only plan preflight, digest required, no trial CSV needed; exclusive output path. `IMPOSSIBLE_AT_PLANNED_N` vs `POSSIBLE_IN_IDEAL_CASE`; reports per-endpoint and per-stratum minima within existing 1–10000 pair limits. Null means the endpoint is unattainable within this range. A binary search uses monotonic exact bounds for extreme counts; no numerical optimization over experimental data.
- `field_preflight_example_v121.json`: actual output for unchanged illustrative v0.120 pilot. At alpha=.0025 (20 one-sided bounds), minimum ideal pairs are 117 blank, 117 iron-only, 57 coin-near-iron = 291 pairs (582 observations). When no discordances occur, proving noninferiority within 5 percentage points requires at least 117 pairs in the nonferrous stratum; a positive improvement cannot pass without discordances. At 20 perfect control placements the upper bound is still 25.89%, and 20/20 target hits yield a lower bound of 74.11%. These are precision/feasibility calculations, not real measurements or a requested testing workload.

Run with the digest recorded for the intended plan:
`python field_preflight.py field_plan_example_v120.json --sha256 090dcf89fed64a32dc5d56cc35932c361ac57fc7b51cf2f618b0b418626c63da`

## Verification
- Baseline 66 tests, 8 subtests PASS. Affected suite after refactor: 82 tests, 8 subtests PASS, including 16 new feasibility tests. Tested exact minimum, one pair below each stratum minimum, ideal synthetic observations against actual qualification bounds, no discordance, unattainable thresholds, schema 1 and digest/plan checks.
- `python -m pytest -q test_field_preflight_v121.py test_field_improvement_v120.py test_field_validation.py test_classification_bench.py test_audit_v118.py`
- No actual field data supplied. No ARM or unrelated DSP replay repeated; unchanged evidence retained.

## External source review and next gate
Bounded searches for the then-transcribed board marking 5902-0386-02 (reading uncertain on review (historical reference not included in this edition)), X-Terra Pro firmware dumps and independent I/Q datasets returned known stock MUU and existing MIS2019/Zenodo data, not an independent executable or demonstrated equivalent native trace. Official https://www.minelab.com/security-vulnerability still lists 1.79.0-3.3.4. Official https://www.minelab.com/contact-us/ lists service/support contact; requesting documented diagnostic/export capability from the manufacturer is an alternative to repeated binary scans, not evidence that such an interface exists. No contact sent. No downloads requested.

Keep native capture, factory executable and custom recovery BLOCKED. After delivery run START_XTERRA_INVENTORY.cmd in original factory state, send generated JSON; no update/reset/disassembly. Do not initiate full qualification trials until an actual candidate, frozen settings and independent plan exist. No reason for further synthetic DSP tuning on the repeatedly analyzed MIS2019 dataset.
