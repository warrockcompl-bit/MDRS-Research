> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.88 — analytical separation and phase limits

Base v0.87. PROJECT_RULES reviewed; no GLOBAL_PROJECT_STANDARD in archive. New question: what information is needed to distinguish overlapping iron/nonferrous target responses and report a stable phase? No repeat of the v0.87 synthetic generator or parameter optimization. No vendor firmware or physical data acquired.

## Source delta (2026-11-29)
- https://github.com/takzen/metal-detector-studio — public documentation describes single-frequency VLF and multiharmonic VLF telemetry, I/Q time-series, phase calibration and NDJSON record/replay/CSV export. Relevant external platform, not evidence of Pro telemetry or available labelled recordings. No capture obtained.
- https://github.com/kzanko/ai-metalyzer — pulse-induction instrument, not directly transferable to VLF; README explicitly says raw and merged CSV datasets are not tracked in Git. Not a new source of I/Q sweeps.
- https://zenodo.org/records/4616496 — spectral magnetic polarizability dataset, 58.3 MB; not established as labelled time-domain sweeps with ground/blank controls. https://zenodo.org/records/11086138 — 24.7 GB data/mesh/code collection for computational spectral signatures; no download attempted at that size. Do not treat computational tensors as Pro measurements.
- https://www.mdpi.com/1424-8220/22/16/5934 — Elson et al., Sensors 2022, laboratory induction measurements on aluminium and steel cylinders with excitation up to 1 kHz. Further data on request. Not the Pro frequency band or target geometry. Useful independent conceptual reference for I/Q phase and amplitude, not a validation dataset.
- Previously identified IEEE DataPort DOI 10.21227/dr68-9t61 remains unacquired. Container DNS lookups failed for IEEE DataPort, Zenodo and raw.githubusercontent.com during this session. No assertion that the resources are unavailable to other users.

## Analytical result (not measured hardware)
For two normalized equal Gaussian envelopes with known centers and width sigma, relative center spacing d = distance/sigma, the inner product is rho = exp(-d^2/4). In the ideal white-noise linear model, the Gram matrix is [[1,rho],[rho,1]], its 2-norm condition number is (1+rho)/(1-rho), and least-squares amplitude standard deviation relative to an isolated normalized template increases by 1/sqrt(1-rho^2). At zero spacing the amplitudes are unidentifiable without additional priors or channels. At d=0.25, 0.5, 1, 2, noise amplification is about 5.70, 2.92, 1.59, 1.08 respectively. This is not an estimate of distance in cm: actual envelope and spatial scale unknown. Unknown centers, unequal envelope shapes, mineralization, correlated noise and coil geometry invalidate the simple quantitative model; do not use these numbers as a universal resolution bound.

For an isolated complex target of magnitude A and additive residual error bounded by E < A, the largest absolute angular error is asin(E/A). E/A = 0.1, 0.2, 0.5, 0.8 implies 5.74, 11.54, 30, 53.13 degrees respectively. At E>=A, zero is possible and phase has no robust guarantee (not a claim that every nonzero vector spans all phases at equality). E is a deterministic bound, not automatically a noise standard deviation. There is no known Pro phase-to-VDI mapping. Future phase confidence should be based on measured residual error and known calibration rather than arbitrary smoothing of integer Target ID. Do not suppress uncertain detections outright; preserve audio/detection separately from classification.

## Consequences for future experiments
- Use isolated targets to estimate response widths at each fixed coil height/sweep speed; only then compare pairs. Include same-phase pairs, iron/nonferrous pairs and unequal strength pairs; record blanks and single targets under matched settings. Unknown template shape is a physical blocker, not a reason to tune the same synthetic filter bank again.
- If raw calibrated I/Q becomes available, evaluate two-template fitting with confidence and compare to single-target hypotheses using independent measurements. If only audio and display ID are available, use the existing passive protocol instead; do not infer I/Q from display ID.
- No change to first-connection or factory baseline process. No device action until delivery.

## Reproduce
`python phase_separation_limits.py` (stdlib) reproduces `phase_separation_v088.json`. `python -m unittest -q test_phase_separation_limits` (NumPy for independent numerical quadrature and angular grid checks): 8/8 PASS. Previous code and reports unchanged; previous tests not rerun. No deployment candidate, no real depth or separation improvement, DSP access BLOCKED.
