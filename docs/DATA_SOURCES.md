# Data sources, reproducibility and attribution

No raw third-party data, vendor firmware, executables, private USB traces, service correspondence or copied technical manuals are bundled. Some original analysis outputs contain project-computed aggregate statistics, calibration parameters, experimental splits and summary counts. They are not a substitute for the original datasets. Use source-specific licenses and cite the source when you use external data or derived results.

| Source | Identifier | Use |
|---|---|---|
| Van Verre, Marsh, Davidson, Cheadle, Podd and Peyton, Magnetic Induction Spectroscopy Data of Buried Objects | [Dataset DOI 10.21227/dr68-9t61](https://doi.org/10.21227/dr68-9t61); [study DOI 10.1109/TGRS.2020.2994814](https://doi.org/10.1109/TGRS.2020.2994814) | MIS2019 archive, whole-sweep benchmark, blank calibration, held-soil/specimen comparisons. Obtain data from publisher, check license. |
| James Elgy et al., MPT data | [Zenodo 8139157](https://doi.org/10.5281/zenodo.8139157) | Complex spectral measurements, repeatability, orientation constraints; historical report records CC BY 4.0 and published MD5. |
| FerroDSP prototype | [Pinned public repository and measurements](https://github.com/neuroandriyanov/FerroDsp/tree/907ac32dc9f1a54ebd4ebbeb8007841bf90f1b5a/docs/measurements/2026-11-10_11) | Independent derived I/Q background and target evidence, not stock Pro ADC samples. No raw NPZ included. |
| Manufacturer and semiconductor documentation | [Firmware sources](FIRMWARE.md), [hardware sources](HARDWARE.md) | Model-specific reference and package observations; no documents repackaged. |

The historical report files retain more detailed citations, local input fingerprints where relevant, and methodological assumptions. If a local file or result referenced in a report is absent, it was not selected for this edition. Obtain authorized inputs or regenerate missing intermediates with the original code. In particular, per-sweep `mis_causal_id_v101.json` was not bundled; rerun `lab/mis_causal_id.py` with the authorized MIS archive to generate it before analyses needing that result. Run each CLI with `--help` to inspect its actual arguments. Do not assume a publicly accessible file is licensed for redistribution.
