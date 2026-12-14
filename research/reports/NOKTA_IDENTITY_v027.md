> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.27 — Nokta identity and header-field audit
Date: 2026-11-29. No vendor program execution, device access or modifications.

## Evidence
The original user ZIP was reopened, its CAB extracted in memory and its managed updater verified against the prior SHA-256. CLR metadata yields 181 MethodDef and 106 Field entries; all 181 bodies were scanned for direct field opcode/token encodings. The new report records candidates, not a general CIL instruction decoder. Selected method fingerprints correspond to reviewed disassembly. Reflection, native code and device-side implementations are not covered.
- PendIDRequest reads model, device type, hardware revision, firmware major/minor and block size into fields. No MCU identifier, flash capacity or serial number occurs in this response reader. The block size is used by ButtonProceed_Click. Device claims are not independent measurement of hardware.
- Header_CropSize: one direct store in Get_Header; no direct read/address candidate across 181 methods. Header_Encryption: declared, no direct store/read/address candidate. This does not identify payload cryptography or exclude other processing paths.
- MainForm_Load calls QueryPorts with true: this branch enumerates existing COM ports. QueryPorts false path has a new-port branch and a fallback enumerating existing COM ports and opening them. Do not treat the normal Detect Device operation as a passive read-only diagnostic or run it with unrelated serial hardware attached. No live behavior tested.
- ST's official product page confirms the STM32F401VB has 128 KiB flash: https://www.st.com/en/microcontrollers-microprocessors/stm32f401vb.html . Its general MCU capabilities are not evidence of the OEM implementation. No external flash identified; original FCC photo URL was unavailable in this turn, so previous chip identification was not independently repeated.
- Targeted English/Turkish/Russian searches: official Ultra and Lite pages still list V7.01 (2023-11-09); no earlier new-generation image found. https://www.noktadetectors.com/metal-detector/simplex-ultra/ and https://www.noktadetectors.com/metal-detector/simplex-lite/ . A new Turkish index https://dedektor360.com/guncellemeler/nokta/simplex-ultra/ points to the same version. Not a distinct binary.

## Reproduce
`python nokta_identity.py ../enc-simplex-system-application-ultra-pro-v7-01.zip -o nokta_identity_v027.json`
`python -m unittest -v test_nokta_identity`
Seven new synthetic tests passed and the original updater report reproduced the expected five sets of counts. Old modules not changed or rerun. No plaintext firmware, key, board conversion, or device-side readout established. Priority is new material or a physical comparison, not more field-count reports.
