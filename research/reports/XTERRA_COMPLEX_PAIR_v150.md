> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.150 — complex single/two-template hypothesis comparison

Base v0.149. PROJECT_RULES retained; GLOBAL_PROJECT_STANDARD.md absent. Active C99, filter coefficients and physical protocols unchanged. No new physical data or hardware access.

## Method and scope
The v149 FIR49 coefficient table and common 120 Hz center-time grid are reused, retaining complex values rather than only magnitudes. Fit normalized real Gaussian response templates (after exact FIR) with free complex amplitudes to 60 output samples. Search interior grid centers; pair separation >=2 output steps (16.67 ms), equal width within each pair. Single and pair widths searched independently. For projections p_i, p_j and real normalized template correlation rho, explained energy is (|p_i|^2+|p_j|^2-2 rho Re(p_i conj(p_j)))/(1-rho^2). Subtract best single explained energy from best pair energy; clip tiny negative results to zero. The pair must exceed both a blank-calibrated energy threshold and a single-target-calibrated improvement threshold. Both methods target 5% marginal blank alert probability using v149 order statistic, not identical observed rates; the complex method additionally calibrates false splits by taking the largest 95% improvement quantile across independent single-width calibration groups. Same center tolerance as v149. Magnitude control uses the unchanged v149 peak/valley rule. Comparisons jointly change phase use, model fitting and extra single-target calibration, not an isolated phase-only ablation. Entire 0.5 s observation window used offline; no real-time latency claim. Computationally expensive exhaustive bank, not MCU implementation.

Seed 150: two widths (10,25 ms); 1500 calibration and 1500 held blanks per noise condition; 1000 single calibration per bank width and 1000 held singles per test width (10,25,17 ms); 128 trials per pair case, 32,256 total pairs. Seed 151: after observing mismatch failure, expand bank to seven widths (10–25 ms in 2.5 ms steps); independent random streams, 1000 calibration and 1000 held blanks per condition, 500 single calibration per bank width, 500 held singles for 10/25/17/19/32 ms (32 ms stress only); 64 pairs per case, 21,504 total pairs. No selection using seed 151 pair outcomes. Synthetic amplitudes, phases, jitter and noise as v149; single amplitudes uniformly 0.4–1.2 with random phase. Both variants see identical observations within each run, not across seeds. No target physics, ADC, ground response, nonlinear interactions, actual sweep speeds or target ID. Do not convert temporal spacing to centimeters.

## Outcomes (model vs magnitude)
| Run / condition | Pair trials | Model resolved | Peak resolved | Held blank alerts (model/peak) |
|---|---:|---:|---:|---:|
| Seed 150 white | 16128 | 12835 | 8657 | 78/82 of 1500 |
| Seed 150 interference | 16128 | 11567 | 8001 | 60/62 of 1500 |
| Seed 151 white | 10752 | 8853 | 5678 | 31/40 of 1000 |
| Seed 151 interference | 10752 | 7950 | 5166 | 48/57 of 1000 |

Seed 151 aggregate: 16803/21504 vs 10844/21504; +5959 resolved (27.71 percentage points). Discordant counts in JSON, paired within each noise condition. At seed 150, weak second target (ratio .4), 10 ms same-phase, 25 ms spacing: white 115 vs 0 of 128; interference 74 vs 0. Illustrative model-dependent grid cases, not detector capability. The complex method can find two overlapping responses even without two amplitude maxima. Global phase rotation leaves scores invariant; the data do not isolate how much benefit derives from phase vs the model fit.

## Critical failure: model mismatch
Single-target false splits, model / magnitude:
| Seed | Width | White | Interference |
|---|---:|---:|---:|
| 150 | 10 ms | 68/41 of 1000 | 43/42 of 1000 |
| 150 | 25 ms | 13/44 of 1000 | 52/43 of 1000 |
| 150 | 17 ms | 678/42 of 1000 | 448/31 of 1000 |
| 151 | 10 ms | 21/20 of 500 | 26/25 of 500 |
| 151 | 25 ms | 3/13 of 500 | 18/34 of 500 |
| 151 | 17 ms | 10/17 of 500 | 26/21 of 500 |
| 151 | 19 ms | 8/17 of 500 | 13/19 of 500 |
| 151 | 32 ms | 295/17 of 500 | 237/30 of 500 |

Seed 151 in-range interpolated widths mostly improve over seed 150 mismatch but samples differ, so this is not a paired A/B across versions. Outside-bank single is readily mistaken for a pair. Do not promote or retune the bank on these stress cases without independently measured single response shapes and blank controls. The 5% calibration target is not guaranteed on out-of-distribution data. No claim of actual physical detection improvement. Next gate: measured isolated response templates, including shape diversity by sweep geometry/soil, independent pairs; evaluate existing passive audio/ID protocols if native IQ unavailable. No further synthetic width tuning alone.

## Literature delta
https://www.sciencedirect.com/science/article/pii/S0021999115005549 describes dictionary-based EMI shape identification and dependence on assumed target shapes (different method; no Pro-specific evidence). https://www.mdpi.com/1424-8220/23/20/8461 reviews model fitting/pattern recognition and limitations of stored signature libraries. No compatible new native data acquired. These are contextual references, not evidence for the simulated performance.

## Reproduce
`OPENBLAS_NUM_THREADS=1 python xterra_complex_pair_v150.py > xterra_complex_pair_v150.json`
`OPENBLAS_NUM_THREADS=1 python xterra_complex_pair_v150.py --expanded > xterra_complex_pair_expanded_v150.json`
`OPENBLAS_NUM_THREADS=1 python -m pytest -q test_xterra_complex_pair_v150.py test_xterra_pair_resolution_v149.py` -> 17 passed (8 new + 9 previous, including phase rotation and independent exhaustive least squares). Prior unchanged C99 PASS retained, not rerun. Factory executable, native ADC, verified recovery and physical validation remain BLOCKED.
