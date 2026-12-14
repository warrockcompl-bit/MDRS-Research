> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.151 — phase-rank guard and identifiability limit

Base v0.150, PROJECT_RULES retained, GLOBAL_PROJECT_STANDARD.md absent. No native data, physical work or C99 change. This is an independent seeded synthetic stress test of a new diagnostic, not further width tuning. Prior bank (seven widths 10–25 ms) and FIR49 unchanged.

## Method
For a 60-sample complex observation z, build the real matrix [Re(z), Im(z)]. Use the squared smaller singular value (direct SVD) as phase-diversity energy. This equals the minimum squared error of a rank-one approximation. For any real envelope f and constant complex amplitude a, z=a f has rank at most one; a real FIR preserves this property. Global phase rotation preserves both singular values. Two same-phase or opposite-phase components are indistinguishable from a single arbitrary real envelope; conversely any complex signal may be represented as one amplitude/phase-varying response. Without stronger physical assumptions, phase diversity alone cannot identify the number of objects.

Seed 152, independent RNG streams per noise condition and purpose. Unchanged v150 thresholds and peak comparator with newly calibrated values. Extra rank gate uses max 95% order statistic across seven single-width calibration groups, then AND with v150 split; same matched-center rule and blank detection threshold. No test-set threshold optimization. Per condition 1000 calibration and 1000 held blanks, 3500 calibration singles, 3500 held singles (three Gaussian widths, four stress shapes). Pair trials 3 widths x 2 ratios x 4 phases x 7 spacings x 64 replicates = 10752 per condition. Entire observation used offline; no causal/MCU claim. The two-lobe and rotating singles are intentionally adversarial mathematical signals, not measured target responses.

## Results
| Condition | Pair trials | Model | Guarded | Peak |
|---|---:|---:|---:|---:|
| White |10752|9158|5111|5514|
| Interference |10752|8134|4062|5053|
| Total |21504|17292|9173|10567|

Held single false splits, counts of 500 each:
| Shape | White model/guarded | Interference model/guarded |
|---|---:|---:|
| 32 ms |283/18|220/18|
| Asymmetric |164/8|101/6|
| Two lobes |312/18|233/8|
| Rotating phase |500/500|498/490|

Phase 0/180 combined: model 7899, guarded 337 of 10752. Phase 45/90 combined: model 9393, guarded 8836 of 10752. A guarded split is a subset of model splits, not a rejection of ordinary detection. Blank model alerts 64/1000 white, 37/1000 interference; peak alerts 62/1000 and 58/1000 respectively. Calibration target 5%, not identical observed rates. Both model and guarded split counts zero on these held blanks. No inference of physical false alarm rate.

## Decision
Reject mandatory rank gate: false splits for constant-phase off-bank singles decrease but true synthetic pair resolution also drops, and rotating-phase singles are almost always falsely split. Optional offline phase-diversity statistic only. No more tuning of this template family without measured isolated target shapes and independently labelled pair passes. Existing C99 and previous evidence preserved. Factory executable, native ADC, verified recovery and physical validation BLOCKED.

Context: https://www.epa.gov/environmental-geophysics/electromagnetic-methods-metal-detectors describes in-phase and quadrature induction measurements, not X-Terra Pro performance; https://pmc.ncbi.nlm.nih.gov/articles/PMC10611253/ discusses primary-field compensation and limitations of different detector configurations. No new compatible native dataset obtained.

Reproduce: `OPENBLAS_NUM_THREADS=1 python xterra_phase_rank_v151.py > xterra_phase_rank_v151.json`. Tests: `OPENBLAS_NUM_THREADS=1 python -m pytest -q test_xterra_phase_rank_v151.py test_xterra_complex_pair_v150.py test_xterra_pair_resolution_v149.py` — 27 passed (10 new, 17 prior). No redundant C99 tests.
