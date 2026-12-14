> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.46 — bounded robust ground-tracking experiment

Continuation of v0.45 evidence gate, not vendor firmware. The previous files and ranking are preserved. No device I/O or external dependencies.

## Method
`robust_ground_tracking.py` uses a causal rolling 0.5 s median of absolute first differences on each I/Q axis, updated every 0.05 s. For independent Gaussian samples, median absolute differences are approximately 0.95387 times the per-axis standard deviation. This estimator is not guaranteed for correlated noise or a changing signal. Entry threshold max(0.065, 3.5 sigma), exit max(0.04, 2 sigma), persistence 25 ms, release 40 ms; 1.2 s maximum freeze, then normal tracking until rearmed. EMA tau 0.2 s. Optional phase prior weights residual along a known ground axis by 0.5; it is an ideal supplied direction, not estimated from a physical device. Parameters were chosen heuristically before the reported sweep, not statistically optimized.

The sweep uses five fresh seeds (731, 997, 2027, 4093, 8123), three ground/noise scenarios as in v0.45, three target amplitudes, three relative phases, two dwell durations, and five modes: 270 matched scenarios, 1350 mode-target evaluations. Blank outputs are reused per seed/ground/noise/mode, not independent repeated measurements. Signed projected target retention compares paired target/blank output with identical noise; values above 100% are possible for a nonlinear model and are not sensitivity gain. Mean values below are descriptive, not confidence intervals or proof of improved detection.

| Mode | Weak retention % | Strong retention % | High-noise blank freeze % | High-noise blank RMS after jump | Ghost RMS |
|---|---:|---:|---:|---:|---:|
| Fast |38.95534|38.95534|0|0.21493|0.13389|
| Slow |94.13494|94.13494|0|1.36362|0.05119|
| Gated v0.45 |50.81166|103.24062|46.41667|0.73580|0.07278|
| Robust |75.28581|93.86520|16.03333|0.49249|0.09655|
| Robust phase |47.31567|92.44312|3.57500|0.26912|0.08056|

The phase-blind variant improves mean weak-target retention and false freeze time versus v0.45 but worsens strong retention and ghost RMS. Phase weighting suppresses false holds more strongly but performs worse on weak targets; its ground-direction prior is idealized. Neither dominates all baselines. No physical depth, hit rate, VDI or commercial DSP conclusion. No further synthetic parameter search is justified without real I/Q data or a new identifiable technical question. Freeze this line of research; return to evidence for exact commercial models and passive controlled measurements when available.

## Reproduction
- `python robust_ground_tracking.py > ground_tracking_robust_v046.json`
- `python -m unittest -v test_robust_ground_tracking test_adaptive_ground_tracking test_ground_tracking_model` — 18/18 PASS (7 new, 11 regression).
