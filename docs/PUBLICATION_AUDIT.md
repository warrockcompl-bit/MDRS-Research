# Post-publication audit — 14 December 2026

This document records the verification of the **original public release v0.1.0** after its publication. It supplements rather than replaces [the release validation](VALIDATION.md).

## Release integrity

| Item | Verified value |
|---|---|
| Repository | [MDRS Research](https://github.com/warrockcompl-bit/MDRS-Research) |
| Published tag | [v0.1.0](https://github.com/warrockcompl-bit/MDRS-Research/releases/tag/v0.1.0) |
| Release commit | [73abc65c051c5962711c8d6685bbcee17faf1581](https://github.com/warrockcompl-bit/MDRS-Research/commit/73abc65c051c5962711c8d6685bbcee17faf1581) |
| Git tree SHA-1 | `91907d05c24fb5416a71a18ab0f303c1779426a1` |
| Tracked files | 545 |
| Local SHA-256 manifest | All 545 file contents matched their publication hashes |
| Public Git history at release | One root commit, no inherited private history |
| License and discovery | MIT, 20 relevant topics, English and Polish documentation |
| Community | Issues and Discussions enabled; no workflow runs observed |

The tag points to the exact release commit. GitHub generates standard source archives for the release; no custom binary or firmware asset is required. Administrative security settings and external search-engine indexing were not independently accessible through the audit interface.

## Additional offline validation

The original five qualified release suites accounted for 708 tests and 263 additional subtests. The matching local release snapshot was used to test modules outside those original named suites, with Python 3.13.5 on Linux x86-64, the original dependency versions and pytest 9.0.2. Plugin auto-loading and inherited pytest options were disabled. Each counted module completed separately with a successful JUnit report and pytest summary. There were no failures, errors or skips in the 34 completed additional modules.

| Module in `lab/` | Tests passed | Additional subtests passed |
|---|---:|---:|
| [test_adaptive_sweep_experiment.py](../lab/test_adaptive_sweep_experiment.py) | 7 | 0 |
| [test_ferrodsp_anchor_audit.py](../lab/test_ferrodsp_anchor_audit.py) | 20 | 0 |
| [test_ferrodsp_background_audit.py](../lab/test_ferrodsp_background_audit.py) | 10 | 0 |
| [test_ferrodsp_integrity_v144.py](../lab/test_ferrodsp_integrity_v144.py) | 11 | 0 |
| [test_ferrodsp_reference_regression.py](../lab/test_ferrodsp_reference_regression.py) | 17 | 0 |
| [test_ferrodsp_target_audit.py](../lab/test_ferrodsp_target_audit.py) | 12 | 0 |
| [test_field_improvement_v120.py](../lab/test_field_improvement_v120.py) | 15 | 6 |
| [test_field_observation_digest_v153.py](../lab/test_field_observation_digest_v153.py) | 10 | 0 |
| [test_field_pilot.py](../lab/test_field_pilot.py) | 6 | 6 |
| [test_field_plan_strict_v152.py](../lab/test_field_plan_strict_v152.py) | 13 | 0 |
| [test_field_power_v188.py](../lab/test_field_power_v188.py) | 8 | 0 |
| [test_field_preflight_v121.py](../lab/test_field_preflight_v121.py) | 16 | 0 |
| [test_field_quick_v205.py](../lab/test_field_quick_v205.py) | 2 | 0 |
| [test_field_range_summary_v223.py](../lab/test_field_range_summary_v223.py) | 5 | 0 |
| [test_field_recorder_json_ambiguity.py](../lab/test_field_recorder_json_ambiguity.py) | 9 | 0 |
| [test_field_schedule.py](../lab/test_field_schedule.py) | 3 | 5 |
| [test_field_validation.py](../lab/test_field_validation.py) | 17 | 0 |
| [test_mis_arm.py](../lab/test_mis_arm.py) | 12 | 0 |
| [test_mis_causal_id.py](../lab/test_mis_causal_id.py) | 8 | 0 |
| [test_mis_efficient_bank.py](../lab/test_mis_efficient_bank.py) | 10 | 0 |
| [test_mis_gap_geometry.py](../lab/test_mis_gap_geometry.py) | 2 | 0 |
| [test_mis_joint_audit.py](../lab/test_mis_joint_audit.py) | 13 | 0 |
| [test_mis_joint_margin.py](../lab/test_mis_joint_margin.py) | 13 | 0 |
| [test_mis_latency_audit.py](../lab/test_mis_latency_audit.py) | 6 | 6 |
| [test_mis_multifrequency_id.py](../lab/test_mis_multifrequency_id.py) | 8 | 0 |
| [test_mis_multigap.py](../lab/test_mis_multigap.py) | 4 | 0 |
| [test_mis_overlap_phase_v124.py](../lab/test_mis_overlap_phase_v124.py) | 12 | 0 |
| [test_mis_periodic_noise.py](../lab/test_mis_periodic_noise.py) | 10 | 0 |
| [test_mis_selective_emi.py](../lab/test_mis_selective_emi.py) | 11 | 0 |
| [test_mis_spatial_audit.py](../lab/test_mis_spatial_audit.py) | 11 | 0 |
| [test_mis_target_id.py](../lab/test_mis_target_id.py) | 10 | 0 |
| [test_mpt_orientation_bounds.py](../lab/test_mpt_orientation_bounds.py) | 8 | 0 |
| [test_mpt_spectral_audit.py](../lab/test_mpt_spectral_audit.py) | 10 | 0 |
| [test_native_workspace.py](../lab/test_native_workspace.py) | 2 | 0 |
| **Additional total** | **331** | **23** |

The earlier and new module sets are disjoint. The combined qualified evidence is **1,039 tests and 286 additional subtests** (not a single full-suite run). Of 133 laboratory test modules, 110 have completed either an original named suite or this additional validation; the two standalone research suites are separate. The remaining 23 laboratory modules are not qualified by this audit: the bounded attempts did not complete all of them. A timeout is not a PASS or evidence of a test failure.

To reproduce an additional test module, install the pinned dependencies, enter the `lab/` directory, and use `python -m pytest -q -ra -p no:cacheprovider test_<module>.py`, replacing the placeholder with a filename from the table. Disable plugin auto-loading and remove inherited pytest arguments for comparable results.

## Worked examples and limitations

- Standard-library ground-tracking demo: valid JSON, nine synthetic scenarios, `synthetic: true`.
- Field schedule using the pinned quick plan and documented seed: 24 rows, 12 paired trials, valid CSV. No observed detector responses.
- [Reproduction commands](REPRODUCE.md#worked-examples).

This audit does not establish a decoded X-Terra Pro firmware, physical detection improvement, Windows or macOS laboratory compatibility, or a full historical regression. The original source tag remains immutable; the post-publication documentation is on the default branch.
