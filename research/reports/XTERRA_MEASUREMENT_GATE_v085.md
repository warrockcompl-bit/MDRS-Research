> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.85 — measurement acceptance delta

Base v0.84. Exact X-Terra Pro scope. No physical data, device contact, firmware write, new executable DSP or modified-image recovery evidence. No new public image obtained: https://usa.minelab.com/x-terra-pro-software-upgrade still describes bundled releases and continuous Auto Noise Cancel in 1.79.0-3.3.4. Existing reference hashes retain 1.69 and 1.79; no third build found in this bounded search. Do not rerun closed decoder scans.

## Fix a blind spot before physical experiments
Existing classification_bench.py counted only pure nonferrous responses in the iron-only false-nonferrous metric. A mixed response is potentially a dig decision, despite not being a strict nonferrous call. Add a separate `dig_candidate` metric (nonferrous OR mixed) in the existing report, including pairwise multi-configuration reports. Preserve all old metrics and input schema. This is a proposed decision policy for coins in iron, not a measured user behavior. Mixed does not count as a correct classification. Unclassified and ferrous responses do not count as dig candidates under this policy. Report blank `signal` separately; do not substitute dig_candidate for all false signals. Existing JSON consumers must tolerate the added key. Synthetic tests only.

## Minimum evidence for a false-alarm cap
For zero observed events in n independent identically distributed trials, the one-sided exact 95% binomial upper bound is 1 - 0.05**(1/n). Twenty independent blank trials with no events still give an upper bound of 13.91%. Minimum sample sizes if zero events occur:

| Proposed cap | One endpoint, 95% | Two endpoints, joint >=95% (Bonferroni) |
|---|---:|---:|
| 10% | 29 | 36 per endpoint |
| 5% | 59 | 72 per endpoint |
| 2% | 149 | 183 per endpoint |

Two endpoints here are blank signal and iron-only dig_candidate for one frozen configuration. Use alpha=0.025 per endpoint; no simultaneous claim across all configurations, settings, depths or conditions. Counts are independent placements, not sweeps. Fixed n, not repeated checking until passing. Nonzero errors require the general exact one-sided binomial interval, not the zero-event formula. Pilot of 20 remains a screening step; do not require this larger sample from the user now. Proposed working acceptance cap 5% for each endpoint subject to feasibility and soil/EMI condition; not a user-approved specification. If data are insufficient, report INCONCLUSIVE rather than declaring success.

## Firmware comparison
After the original USB inventory and factory baseline, a controlled comparison of stock 1.69 versus stock 1.79 is a possible positive-control experiment for continuous Auto Noise Cancel in varying EMI (manufacturer-documented change), not a presumed depth improvement. Do not downgrade or update as part of first session. Only if later justified, use official packages and repeat same coil, target placements, frequency, sweep geometry, calibrated ground balance and sensitivity; log noise-cancel method and channel. Avoid artificially generating mains interference. Separate the version effect from noise-cancel duration and time-varying EMI, and do not attribute differences to a decoded DSP algorithm. No custom write. Existing BENCH_PROTOCOL.md and FIELD_COMPARISON_v050.md still apply; this delta refines the mixed-response and uncertainty gates.

## Validation and blockers
Three added tests cover mixed iron response, all response classes and matched mode. Existing classifier tests run as affected regression. No Windows or detector tests, no other regression rerun. Actual DSP, exact main processor, and modified image acceptance remain unresolved. First physical step unchanged: START_XTERRA_INVENTORY.cmd on delivery, share generated JSON, do not update. No new downloads needed.
