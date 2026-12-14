> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.45 — target-aware synthetic baseline tracking

Continues the specific v0.44 evidence gate. Independent model only; no commercial firmware, physical depth or classification inference. No external dependencies, no device I/O. Purchase ranking unchanged.

## Reproduction
- `python adaptive_ground_tracking.py` reproduces `ground_tracking_adaptive_v045.json`.
- `python -m unittest -v test_adaptive_ground_tracking test_ground_tracking_model` — 11/11 PASS (6 new, 5 dependency regression).

The tracker uses the same EMA alpha as v0.44. Residual magnitude exceeding 0.22 normalized units freezes updates for up to 1.2 s continuously, then applies an update clipped to the threshold. A below-threshold residual rearms the hold. The parameters are illustrative, not optimized. Comparator time constants: 0.2 and 5 seconds. 200 Hz is assumed baseband rate. The 18 paired scenarios use three ground/noise conditions, three target amplitudes, two relative phases, and a one-second rectangular target. All modes see identical samples; a blank counterfactual uses the same noise. Target retention is the signed projected incremental output relative to the known input target, not absolute signal energy. Nonlinear tracking may produce retention above 100%; that is not a gain in physical sensitivity. Blank RMS, freeze fraction and post-target ghost RMS quantify failure modes separately. No independent statistical replicates or tuning/validation split; no claims of generalization.

## Results and limits
At phase 0, low noise and smooth ground, strong target retention is 20.1146/90.6799/100.5941% (fast/slow/gated). Weak target (amplitude 0.12) is 20.1146/90.6799/20.1146%. In low noise with a 0.8-unit ground jump, post-jump blank RMS is 0.138764/1.355679/0.565014. With high noise and jump, gated blank freeze fraction is 45.9167%, and post-jump blank RMS is 0.774015 vs 0.216949 fast. The gate can mistake ground or noise for targets, lose weak targets, and leave ghost residuals. Its timeout is not a detector-specific discriminator. No proven universal improvement. Existing firmware and electronics blockers unchanged.

## Next evidence gate
One bounded experiment: estimate noise robustly and compare phase-aware gating and persistence/hysteresis against these fixed baselines using independent seeds and weak targets. Stop synthetic tuning if no transferable improvement; real raw I/Q data remains required for commercial-device conclusions. Do not treat synthetic success or test count as purchase evidence.
