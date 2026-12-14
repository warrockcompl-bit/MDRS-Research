> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.126 — causal ID channel isolation and reference calibration

Base v0.125; PROJECT_RULES.md reviewed; no GLOBAL_PROJECT_STANDARD.md found. No physical detector available, user will notify. No device writes, production C99 DSP change, threshold changes, or independent physical validation.

## Fixed defect
The causal anchor previously rejected a usable first-channel response if the second channel's filtered magnitude was zero, and required five finite channels even for single-frequency evaluation. `anchors(..., channels=1)` now uses only channel one, accepting one-, two-, or five-column input. Dual mode still requires its two channels. Causal, confidence, sequential and calibration-drift research scripts explicitly choose channel count; sequential mode treats unavailable/nonfinite auxiliary windows as unavailable, without discarding the single-channel output. No change to the existing first-alarm algorithm or decision thresholds. Historical reports v0.101, both v0.102 ID reports, and v0.125 were reproduced with exact JSON value equality on the original MIS2019 data; no change to archived reports. The separate historical oracle-only multifrequency models retain their input contracts.

## Static affine receiver calibration (offline)
`iq_affine_calibration.py` fits y=xM+b on known complex reference pairs; corrects by solving the 2x2 system. Independent labeled reference validation reports complex RMS and phase error above an explicit amplitude floor, including count of excluded phase samples. Rank-deficient and ill-conditioned reference geometry/receiver mappings rejected. Default condition limit 100 is an engineering numerical safeguard, not a hardware acceptance specification. A condition number does not bound absolute gain or noise; separate validation is essential. Unknown soil alone does not establish an absolute complex reference. No estimation of time-varying drift, nonlinear distortion, clipping or actual Minelab calibration. A signal that is absent cannot be calibrated.

`iq_calibration_bench.py`: 400 deterministic synthetic receiver realizations, 100 per per-component Gaussian noise standard deviation; 64 fitting references, 32 distinct held references per realization, plus 32 held references acquired after additional 5° drift. Reference amplitude ranges 0.1–1 in validation. Synthetic offsets, rotation, unequal gains and cross-coupling. No parameter selection on MIS2019. Maximum phase error across each group, degrees:

| Noise SD | Uncorrected | Corrected | Post-calibration 5° drift |
|---|---:|---:|---:|
| 0 |57.7344|<1e-10|5.0000|
| 0.0001 |52.0229|0.1988|5.2149|
| 0.001 |40.5003|1.5037|6.8334|
| 0.01 |46.7890|17.6900|17.3765|

The groups contain different randomized receiver matrices; raw worst cases are not a monotonic noise curve. These noise levels and distortions are not measured device specifications. Static calibration is promising only if independent physical reference data become available. It does not solve drift or low SNR. No automatic promotion, no change to reference detector.

## Verification
85 affected pytest cases passed, 18 new. Four historical reports reproduced as identical JSON values. Run `python -m pytest -q test_iq_calibration_v126.py test_mis_causal_id.py test_mis_id_drift_v125.py test_mis_multifrequency_id.py test_specimen_generalization.py test_mis_target_id.py test_mis_overlap_phase_v124.py test_mis_joint_audit.py`. Synthetic report: `python iq_calibration_bench.py --output fresh-calibration.json`. Measured replays: `mis_causal_id.py`, `mis_confidence_audit.py`, `mis_sequential_audit.py`, `mis_id_drift_audit.py` each with MIS2019.zip and `--output` fresh path.

## Independent evidence search
2024 paper DOI 10.1109/TGRS.2024.3410530 describes measurements of 14 objects using MIS and GPR; no downloadable raw MIS file verified in this search. https://sejong.elsevierpure.com/en/publications/multi-sensor-fusion-for-remote-sensing-of-metallic-and-non-metall/ . The Turkish thesis https://polen.itu.edu.tr/entities/publication/a515c583-9283-4f28-b32e-a20ebab13fe7 describes multichannel phase/amplitude measurements including a coin, but no downloadable raw labeled sweeps verified. Neither counts as independent validation. No raw dataset bundled. No manufacturer contact sent. Native capture, factory executable and verified recovery remain BLOCKED. No user action needed before delivery.
