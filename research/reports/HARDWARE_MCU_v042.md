> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.42 — X-Terra Pro U700 marking evidence
Date: 2026-11-29.

## New evidence, not a repeat of radio identification
Local original FCC exhibit 6366015 (three pages), SHA-256 independently computed: `6d074fa504eb62184cbf386d931ae0136457214f3bb02183e2c499f9548e1530`, matching the previous provenance record. Original JPEG images extracted with `pdfimages -j` rather than rasterizing the page. Page 1 lower image 1138×760 and page 3 lower image 1115×833 show the same U700 package in different orientations. Earlier v0.22 and v0.23 reported main MCU unreadable; this is a new bounded attempt on the supplied original photo pixels.

Raw crops (zero-based pixel bounds, exclusive right/bottom) and derivatives are retained in `evidence_v042/`. Page 1: (767,485,848,568), rotate +90°, grayscale/autocontrast cutoff 1%, bicubic enlargement to 498×486. Page 3: (237,119,305,182), rotate -90°, grayscale/autocontrast cutoff 1%, bicubic enlargement to 504×544. No generative enhancement or OCR. Enlargement creates no new optical information.

- U700 reference and ST logo visible (high confidence). Corner designations A10/K10 and A1/K1 suggest a 10×10 ball grid. The package is distinct from the already established nRF5340 U1001 radio IC.
- Marking appears consistent with `STM32H7...`; `STM32H723` / `VGH6` is a candidate reading (medium-low confidence), not a verified part number. Other compatible packages, e.g. H743VGH6, exist; pin-grid clues do not discriminate them. Candidate main processing role inferred, not traced. Exact type, clock, memory usage and ADC routing remain unverified.
- Page 1 lower image has an unpopulated rectangular footprint near the two large electrolytics; eight visible pads per side. Crop bounds (244,301,313,373), enlarged to 414×432. This adds reproducible location/pad evidence to v0.22; the possible U202 reference is not sufficiently legible in the crop to assert. No new Equinox image available for independent comparative verification. No part function or Multi-IQ causal link inferred.

## Candidate datasheet implications (conditional only)
ST primary product pages: https://www.st.com/en/microcontrollers-microprocessors/stm32h723vg.html (Cortex-M7, up to 550 MHz, 1 MB flash, 564 KB RAM, two 16-bit ADCs, TFBGA100 variant H6); https://www.st.com/en/microcontrollers-microprocessors/stm32h743vg.html (another H7 TFBGA100 candidate, up to 480 MHz). Package match is not identification. Compared with previously identified Nokta STM32F401VB (84 MHz M4, 128 KiB flash, 64 KiB SRAM), the candidate has more nominal compute resources; no inference of actual DSP throughput, depth or Multi-IQ capability. Actual Minelab CPUAPP/CPUNET are separate radio components; package sizes cannot be interpreted as raw application flash size without knowing packaging.

## Gate and next step
PARTIAL: U700 manufacturer/reference and candidate family; BLOCKED: exact part, analog signal path, actual clocks, plaintext and measured performance. A clear macro image of U700 from a known Pro revision or documented service BOM would resolve identity; no request to open or buy a detector. Existing user PDF exhausted for this question. Do not repeat image enlargement or firmware scans absent new evidence. Next priority is new model-specific source or controlled physical data. No purchase ranking change. No firmware modification, vendor execution or hardware contact. Documentation and evidence only; previous test results retained without rerun.
