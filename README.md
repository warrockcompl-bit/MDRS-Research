# MDRS Research — Minelab X-Terra Pro firmware & metal detector DSP

[Polski](README.pl.md) · [Download v0.1.0](https://github.com/warrockcompl-bit/MDRS-Research/releases/tag/v0.1.0) · [Research findings](research/STATUS.md) · [FAQ](docs/FAQ.md) · [Reproduce the experiments](docs/REPRODUCE.md) · [How to contribute](CONTRIBUTING.md) · [Citation](CITATION.cff)

**Independent, unofficial, open research on metal detectors:** firmware update package analysis, VLF electromagnetic induction, digital signal processing (DSP), I/Q demodulation, ground tracking, target identification and repeatable field measurements. The primary device is the **Minelab X-Terra Pro**; EQUINOX, CTX 3030, GPZ and Nokta Simplex are comparison sources, not assumed-compatible platforms.

> **Research status:** firmware recovery is blocked pending new evidence. No modified X-Terra Pro firmware, Multi-IQ unlock, increased detection depth, or successful device flashing has been demonstrated. This repository is a research toolkit, not a firmware installer. The included DSP is independent reference code, not Minelab's source code.

## Why this repository exists

MDRS investigates whether independently verifiable evidence can improve understanding of the X-Terra Pro's hardware, update format and detection pipeline. We publish reproducible methods, negative results, test fixtures and original analysis code to help researchers avoid repeating dead ends. We welcome device-specific evidence and independent replication rather than speculative claims.

## What is included

| Research track | Contents | Start here |
|---|---|---|
| Firmware format | Offline MLB/ML3 and Nokta package metadata, PE inspection, passive PCAPNG/COBS/CRC review; historical observations | [Firmware findings](docs/FIRMWARE.md) |
| Detection DSP | Python and C99 reference models, ground tracking, phase/IQ calibration, causal streaming, filtering, separation | [DSP guide](docs/DSP.md) |
| Hardware | Evidence boundaries, STM32H7 and PCM186x references, measurement limitations | [Hardware guide](docs/HARDWARE.md) |
| Measurements | Controlled paired field protocols, data recorder, evaluation and synthetic examples | [Measurement guide](docs/MEASUREMENTS.md) |
| Research record | 145 original historical reports, negative results and current open problems | [Research index](research/INDEX.md) |

## Quick start (offline)

Download the [versioned source archive](https://github.com/warrockcompl-bit/MDRS-Research/releases/tag/v0.1.0) or clone the tagged release:

```bash
git clone --branch v0.1.0 --single-branch https://github.com/warrockcompl-bit/MDRS-Research.git
cd MDRS-Research
```

A small demonstration runs using only Python's standard library: `python lab/ground_tracking_model.py`. It produces nine synthetic I/Q ground-tracking scenarios as JSON, not detector measurements. [More offline examples](docs/REPRODUCE.md#worked-examples).

Install Python 3.13 (the verified environment). A compatible GCC compiler is needed only for native C tests. No detector, firmware download, account, network access during execution or device connection is required for the selected smoke tests.

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python tools/run_tests.py smoke
```

Use a trusted local input with the read-only package inspector:

```bash
python lab/analyze.py --help
python lab/package_inventory.py --help
python lab/field_recorder.py --help
```

Optional: run `python tools/run_tests.py native` for C99 reference tests, `python tools/run_tests.py extended` for additional offline format/USB/Nokta controls, `python tools/run_tests.py chronology` for seq405, and `python tools/run_tests.py geometry` for the independent record-length experiment. [Full usage and limitations](docs/REPRODUCE.md).

## Main findings

- Factory host-side update packaging and several transfer boundaries were independently characterized. The receiver-side Control Pod transformation and executable detection code remain unknown.
- An executable update receiver was recovered from a historical **CTX 3030** package. Its tested full-input format did **not** accept either investigated X-Terra Pro Control Pod body. Do not equate older models with Pro.
- Independent external MIS and MPT measurements, synthetic I/Q experiments and C reference implementations provide testable methods; none establish performance of the factory Pro firmware.
- USB connection to the tested X-Terra Pro enters PC mode instead of normal detection; an update trace is not a detection waveform.

Explore the [complete offline tool catalog](docs/TOOL_CATALOG.md). See the [evidence matrix](research/STATUS.md) for precise limitations and [open research questions](research/OPEN_QUESTIONS.md) for collaboration.

## Validation and release scope

Public research edition **0.1.0** is a curated snapshot of checkpoint v0.225 and subsequent research through seq413 (13 December 2026); it is not a new official internal MDRS checkpoint. It contains original research code and historical research findings, not private captures, firmware binaries, vendor executables, correspondence or private Git history.

Publication-package verification: **708 selected tests + 263 additional subtests passed** across the smoke (243), native (60), geometry (5), extended offline (391), and chronology (9) suites on Linux x86-64, Python 3.13.5. The original three unchanged suites retain their verified results; the two new suites were run separately. The full selected suite was attempted but not completed within the execution budget; Windows and physical detector tests were not run for this edition. See [validation](docs/VALIDATION.md) and the [independent post-publication audit](docs/PUBLICATION_AUDIT.md) for additional results and exact release identifiers.

## Contribute and cite

- [Start here: research collaboration and evidence needed](https://github.com/warrockcompl-bit/MDRS-Research/issues/1)
- [Good first issue: reproduce a synthetic example on Windows or macOS](https://github.com/warrockcompl-bit/MDRS-Research/issues/2)
- [Questions and discussions](https://github.com/warrockcompl-bit/MDRS-Research/discussions)

We particularly welcome specialists in STM32 embedded systems, passive USB/HID analysis, electromagnetic induction, VLF metal detector DSP and reproducible research. Use an issue with precise model/revision, input provenance, method and evidence. See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). Use the [citation file](CITATION.cff) when referencing this project.

Original MDRS materials are available under the [MIT license](LICENSE); see [third-party sources and attribution](NOTICE.md). Minelab, X-Terra, EQUINOX, CTX and Nokta names identify the products studied. This is not an official product, authorized service tool, or a recommendation to modify a detector.
