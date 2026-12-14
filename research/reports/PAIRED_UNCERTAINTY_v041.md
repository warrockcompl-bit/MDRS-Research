> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.41 — paired uncertainty and tuning decision gate
Date: 2026-11-29. No physical data collected.

## Delta and rationale
The v0.40 pilot required uncertainty for the paired difference; classification_bench.py previously reported marginal Wilson intervals, the observed difference, and an exact McNemar p value, but no paired-difference interval. Extend the existing tool rather than add another parser. Existing CSV, CLI and numeric metrics remain unchanged. JSON adds `paired_difference_ci_95` to each metric in both two-way and multi-configuration mode; limitation strings updated. Archived historical example remains unchanged.

For n matched placements, let a and b count A-only and B-only positive responses for the chosen metric. The population rate difference is p_a - p_b, estimated by (a-b)/n. Each discordant count has a marginal binomial distribution under independent identically distributed placements. Invert the binomial CDF to construct four one-sided exact bounds with tail probability .0125 each. Subtract the opposing bounds and clip to [-1,1]. Bonferroni gives at least 95% coverage for an individual difference (apart from numerical precision), without assuming a and b independent. Conservative, not an optimal-width interval. No simultaneous coverage claimed across metrics/strata/comparisons. Repeated sweeps or dependent placements invalidate the sampling assumption.

## Synthetic examples (not detector results)
- 20 placements, no discordance: A-B = 0 pp, interval approximately [-19.68,+19.68] pp. Identical observed responses do not establish equivalence.
- 20 placements, six B-only and zero A-only calls: A-B = -30 pp, interval approximately [-57.36,+9.45] pp. Conservative interval includes zero even if exact McNemar p is .03125; procedures differ and need not agree.
- 100 placements, no discordance: interval approximately [-4.29,+4.29] pp. This is illustrative, not a universal sample size recommendation.

## Ground Suppressor pilot gate
For blank signal (false alarms), positive A-B favors B. For useful coin call, positive A-B indicates loss with B. Before confirmatory testing define practical margins for blank improvement and allowable copper/silver loss. Require lower bound of blank A-B to exceed improvement margin and upper bound of each coin A-B to be below allowable loss; a joint claim needs multiplicity control beyond the per-metric intervals. Otherwise treat results as inconclusive or a tradeoff; never interpret silence alone as improved detection. No margins imposed automatically because no empirical performance target has been established.

## Verification
`python -m unittest -v test_classification_bench test_bench_analysis`: 34/34 PASS (6 new tests, 28 retained affected tests). Includes zero discordance, symmetry/bounds, exact inversion, invalid counts, larger sample, pairwise/matched integration. Prior unrelated code unchanged, prior test results retained. Standard library only. No vendor code executed, no physical detector accessed, no decrypted firmware or modification. Firmware/DSP and physical-performance evidence remain BLOCKED. Purchasing ranking unchanged.
