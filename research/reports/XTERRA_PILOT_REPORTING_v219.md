> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.219 — separate exploratory reporting from confirmation

Base: canonical v0.218, archive SHA-256 `a879b2b983c32984c01645ed31adacc0bbf2e305562b39199a8b224adc019571`, manifest SHA-256 `219b373b9cec328462a629686c4db72293410fe19c57e622cc889bf390585d6f`. Reservation `MDRS-20261204-219`. `PROJECT_RULES.md` retained unchanged. Global PDS 1.11.9 parent pin retained; remote not reverified.

## Reproduced defect

A historical quick pilot export (one completed pair, exact v205 plan, seed 205) made by the unmodified v0.218 recorder returned `INCONCLUSIVE` with zero metric rows. This prevented inspection of the completed paired observations until the whole plan was filled. More importantly the recorder applied inferential decision semantics to explicitly exploratory plans, even when they cannot demonstrate the stated performance thresholds. The independent command-line analyzer required the operator to remember `--descriptive`.

## Change

The recorder and standalone analyzer now automatically use descriptive paired summaries for the four exact bundled exploratory/example plan byte digests (v113, v120/default, recovery pilot v187, quick pilot v205). The existing paired analysis computes `n`, planned denominators, baseline/candidate counts, only-candidate/only-baseline discordances and the observed difference. Partial pairs do not enter paired denominators, and missing sweeps are not no-signal observations. An empty or partial pilot receives `DESCRIPTIVE_PARTIAL`; a complete pilot receives `DESCRIPTIVE_COMPLETE`. Neither is a qualification decision. Reports do not contain confidence intervals, per-endpoint verdicts or the simultaneous confidence level. The recorder adds `pilot_metadata.assessment_mode = DESCRIPTIVE_ONLY` to new exploratory exports. Exact plan bytes, randomization, SQLite schema, observation CSV and configuration/threshold definitions remain unchanged.

The 1600-pair v188 confirmation plan is not an exploratory plan and retains the original inferential path. Unknown/custom plans retain the original behavior; for an exploratory custom plan use `--descriptive` with the standalone analyzer. Plan identity uses full SHA-256, not filename; editing a published plan creates a different plan. The low-level `assess` API retains explicit `descriptive` semantics for mathematical testing and historical reproduction. No general qualification is implied for an arbitrary custom plan.

The verifier still exactly reproduces pre-v219 reports without the mode marker, and the CLI displays a warning for historical exploratory reports. This is historical consistency, not a qualification endorsement. Re-export an existing SQLite session to obtain the descriptive report without changing any observations. New marked exports must match the corresponding descriptive report exactly. A coherent replacement of the whole data set is still not detectable without independent evidence.

## Verification

- Reproduced the parent defect using Python imports directly from the exact parent archive; `Parent: INCONCLUSIVE paired metrics: 0`.
- Field regression, 12 test modules: 127 passed and 17 subtests passed. Eleven new test cases: four exact pilot identities, four standalone CLI equivalents, unchanged confirmation semantics, historical export and CLI warning, malformed mode rejection. Updated only pre-existing assertions of intended exploratory status and explicitly descriptive analyzer equivalence.
- Related `test_audit_v118.py` and `test_classification_bench.py`: 35 passed and 6 subtests passed. Logs and JUnit XML are in `regression_evidence_v219/`.
- All observations used for these tests are synthetic. Physical detection, Flash operations, Windows and full unrelated regression NOT_RUN. The existing v218 full Linux comparative regression is historical, not repeated in v219. No firmware or DSP changes. No new firmware/revision evidence was obtained; Control Pod recovery remains BLOCKED, without repeating closed source scans.
