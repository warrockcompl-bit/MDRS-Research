> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.86 — detection at calibrated false-alarm thresholds

Base v0.85: 209 files, CRC PASS. PROJECT_RULES reviewed. No GLOBAL_PROJECT_STANDARD present. No device connected, no executable firmware recovered. New question not covered by v0.46 retention experiment: does integrating sweep-shaped signals improve *localized threshold crossings* at comparable blank false-alarm rates? This is not parameter optimization of v0.46.

## Independent evidence
- https://research.manchester.ac.uk/en/publications/detection-of-metallic-objects-in-mineralized-soil-using-magnetic-/ — Van Verre et al., IEEE TGRS 59 (2021), article 9112348. Reports 1669 passes, 14 objects, three soils and three depths; >99% detection at <5% false positives for their MIS instrument and experimental protocol. Not transferable to the Pro. Dataset DOI https://doi.org/10.21227/dr68-9t61; retrieval blocked by IEEE DataPort robots policy in this session; no samples acquired or processed. A valuable independent validation input if it becomes available.
- https://patents.google.com/patent/US9239400B2/en — target/ground source separation; illustrated multichannel PI example, checks model independence. Not evidence of Pro implementation.
- https://patents.justia.com/patent/9366779 — Minelab soil subspace modeling, multiple demodulated channels. An important dimensionality constraint: if instantaneous I/Q spans R² and two independent soil components span R², orthogonal subtraction leaves zero residual. Multiple independent measurement channels or temporal/model priors are necessary; merely adding a second ground vector to a two-channel projector destroys targets too. This is a linear-algebra consequence, not an assertion about the actual Pro receiver.
- https://github.com/Ronin0000/OpenDD-MF and https://github.com/takzen/metal-detector-dsp — known v0.35/v0.44 leads, not new firmware or a compatible decoder. https://usa.minelab.com/blog/article/x-terra-pro-software-upgrade confirms stock offline upgrade and rollback; no new inner image acquired. Targeted public searches found no reproducible new decoder or exact Pro main PCB identification. No proof of absence.

## Reproducible synthetic experiment
Python + NumPy 2.3.5. Three methods: sample peak after causal EMA (0.2 s); normalized Gaussian matched FIR bank after EMA; normalized detrended Gaussian FIR bank on raw complex signal. Three widths (sigma 45/90/180 ms); subtract DC and linear trend for the third method. Synthetic signal at 200 Hz, 3 s per sweep. Variable target phase, center, width and asymmetry; white noise, correlated noise, smooth changing ground, or ground step plus interference. Each method uses same search interval and same input. 1200 calibration blanks; 1200 held-out blank sweeps and 3600 target sweeps (three amplitudes on each shared blank) per evaluation. Thresholds selected on blank calibration only, strict >, nominal pooled 5%. The second experiment uses known regime for calibration (oracle) and a fresh independent test seed; it is diagnostic, not a real adaptive classifier. Local hit means any crossing within ±0.20s of target center; chance crossings are quantified by matched blank near-window counts. Not a true causal attribution of hits. Largest centered filter delay 108 samples = 540 ms at modeled rate, possibly unsuitable for separation; no MCU profiling. No real depth, separation, classification or battery claim.

| Method | Pooled blank alarms /1200 | Pooled local hits, weak /1200 | Oracle blank alarms /1200 | Oracle local hits, weak /1200 | Oracle local hits, medium /1200 |
|---|---:|---:|---:|---:|---:|
| Peak EMA |71|14|62|31|95|
| Matched EMA |69|26|74|111|371|
| Detrended bank |67|38|66|354|560|

Oracle weak matched-blank local crossings: 21, 27, 26 respectively. Pooled weak matched-blank crossings: 13, 25, 34. In pooled evaluation all blank alarms arise in ground-step regime, and weak local hit counts are close to chance; pooled thresholds are ineffective. Oracle calibration improves discrimination under benign noise, but is not available automatically and does not consistently control false alarms per regime (detrended smooth ground: 29/300, 9.67%). Ground-step weak oracle local hits: 5/300, 7/300, 10/300; associated blank near-window counts: 5, 8, 8. Delay and poor robustness rule out treating the FIR bank as a deployment candidate now. The experiment shows why a real adaptive noise/ground estimate and paired target+blank measurements matter; it does not prove firmware improvement. No tuning on held-out results. Future testing requires real I/Q telemetry or independently acquired data with compatible measurement channels. Do not keep sweeping synthetic parameters without new evidence.

## Reproduce
`python -m unittest -q test_sweep_detection_experiment` (9 tests)
`python sweep_detection_experiment.py > sweep_detection_v086.json`
Prior modules unchanged; no full regression, no vendor binary run, no live USB/MCU verification. The v0.85 inventory/measurement procedure is unchanged. Primary blocker remains access to executable DSP and compatible raw input; no additional purchases required now.
