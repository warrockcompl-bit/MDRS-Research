# Reproducible metal detector field tests — recovery speed, depth and separation

Original research includes controlled paired trials, counterbalanced schedules, explicit recording of blank/iron/coin controls, a local SQLite recorder and strict validation of exported observations.

- Read [controlled measurement protocol](../research/reports/BENCH_PROTOCOL.md).
- For a small exploratory Recovery Speed comparison: `python lab/field_recorder.py --help`. The bundled `field_plan_quick_v205.json` is a plan, not measured data.
- For paired range/separation sessions: `python lab/range_sessions.py --help`. The corresponding Windows launcher in `lab/` is offline and does not connect to a detector.
- Use `python lab/field_validation.py --help` to inspect the validation interface. Exploratory data must not be presented as confirmed improvement.

Key reports: [field validation](../research/reports/XTERRA_FIELD_VALIDATION_v113.md), [qualification preflight](../research/reports/XTERRA_FIELD_PREFLIGHT_v121.md), [range/separation pilot](../research/reports/XTERRA_RANGE_SEPARATION_PILOT_v220.md), [repeated sessions](../research/reports/XTERRA_REPEAT_SESSIONS_v224.md), [comparison of repeated evidence](../research/reports/XTERRA_SESSION_COMPARISON_v225.md).

All tests in this public release use synthetic or previously derived test statistics. No fresh device or field measurement was performed. Use lawful locations and appropriately controlled test objects; avoid sharing precise personal locations or serial identifiers.
