> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.120 — predeclared improvement gate
Base: v0.119, 378 files, CRC PASS. PROJECT_RULES.md retained. No new physical detector, executable DSP, native I/Q or firmware change. First-connection collector remains unchanged.

## Why
The v0.113 gate checks absolute control rates, absolute nonferrous detection floors and paired noninferiority. A passing candidate can be merely equivalent to baseline. That is insufficient to claim measurable improvement, which is the current project goal. Schema 2 adds an explicit positive improvement margin for at least one predeclared endpoint. Schema 1 behavior is preserved for valid inputs; a schema 1 plan with improvement fields is rejected to avoid accidental omission. Older releases reject schema 2.

## Procedure
Use `field_plan_example_v120.json` as an illustrative pilot only. `improvement: {"dig_candidate": 0.05}` in the nonferrous coin-near-iron stratum requires at least five percentage points greater dig-candidate rate, with the paired lower simultaneous confidence bound at or above the margin. For blank controls only `signal` is accepted; for iron-only controls only `dig_candidate` is accepted. Improvement for these controls means fewer false calls. For nonferrous strata `signal` and/or `dig_candidate` are allowed; improvement means more calls. Each positive margin must be strictly between 0 and 1. All selected endpoints must pass, as must every existing safeguard. A mixed response remains only a dig candidate, not proof that the coin was separately localized. For a claim of separation, require separately recorded localization/response geometry, iron-only and blank controls; this gate alone cannot establish separation. Fix and record actual settings, target geometry, depth, coil, firmware, trial order and plan digest before data acquisition. Avoid treating repeated swings at one placement as independent trials.

The new gate allocates four additional one-sided exact binomial bounds to each improvement endpoint, conservatively accounting for both favorable and unfavorable paired discordances; all endpoints remain jointly protected by Bonferroni. The example has 20 bounds (alpha .0025 each). With zero observed false calls, 117 independent placements in a control stratum are needed for its upper bound to be at most .05, rather than 20. This is an optimistic precision calculation, not a sample-size/power recommendation; use an appropriate predeclared design. No full-size physical test requested now.

`python field_validation.py field_plan_example_v120.json observations.csv --sha256 RECORDED_DIGEST -o validation.json`

## Retrospective evidence check
`mis_guarded_v105.json`, nominal `consensus_frozen_limit`, empty: two favorable (old-only alarms), zero unfavorable, four both, 168 neither. The reduction from 6/174 to 4/174 is only 1.15 percentage points, relative 33.3%. Exploratory exact one-sided paired sign/McNemar test p=.25, assuming independent pairs, with no multiple-comparison correction. These same repeatedly analyzed data do not validate improvement. No change to the candidate or threshold, no new data replay. CSV parsing now rejects malformed quoting rather than treating it as a valid row.

## Verification
- Baseline affected suite: 68 tests, 8 subtests passed (field/classification and identity). Post-change affected field/classification/audit suite: 66 tests, 8 subtests passed, including 15 new tests.
- 150 exact bound comparisons against SciPy 1.17.0: max absolute error 2.78e-14. 15 valid schema-1 fixture comparisons against v0.119 identical. No actual field observations supplied. Historical DSP/ARM results retained; no changes to DSP or Windows script.
- No new binary, no new hardware evidence or demonstrated recovery. No repeated decoder searches or DSP tuning on MIS2019. Next meaningful gate remains `START_XTERRA_INVENTORY.cmd` after delivery; send JSON only. No update/reset/disassembly for that session.
