> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.29 — package inventory and recovery evidence
Date: 2026-11-29. No vendor software execution, device connection, firmware writes or extraction of protected plaintext.

## Measured results
- Original ZIP: six entries (three substantive files, three AppleDouble metadata files). The ZIP's installer entries carry 2023-01-20 timestamps and BIN carries 2023-11-07. Archive metadata is not authenticated build history.
- CAB: 28 entries; 16 MZ files, 3 XML, 2 DER-like, 1 ICO-like, 6 other. Every entry screened for the observed Nokta header, plausible model/unit/version fields and bounded payload. One match in outer BIN, none in the remaining outer files or 28 CAB entries. This rules out another readily identifiable image in this observed format within those directly inspected byte sequences, not all possible nested/compressed/encrypted representations.
- CLR #US heap: 174 strings, 181 method bodies screened. Eight diagnostic messages have matching ldstr opcode/token encodings, recorded by method and offset in JSON. Downgrade warning and model/revision mismatch are in CheckConfiguration; transfer and partial failures in ButtonProceed_Click; duplicate COM warning in QueryPorts; driver failures in MainForm_Shown. These are static evidence candidates, not exhaustive decoded control flow or proof of recoverability.
- The downgrade warning is not evidence of successful rollback on Simplex NG. No original V7.00 image obtained. Official older Simplex+ rollback restrictions are not transferable to NG.

## Recovery distinctions and decision gate
1. Standard Nokta update: ordinary vendor-supported software operation. No verified interrupted-update recovery for this exact model/revision.
2. ST system-memory bootloader: independent factory ROM feature, documented by ST. Board routing, access and protection configuration are unknown for EVA2. Access to factory ROM does not imply a recoverable copy of proprietary application/calibration data. No assumption of exposed DFU or usable debugger.
3. Factory/service recovery: no verified complete stock flash image, configuration provisioning, or calibration restore procedure. Do not test alternative images on a working unit before confirming recovery on the exact model/revision.
4. Next meaningful evidence: a separate genuine firmware version, service recovery documentation, or actual board/normal update observations. For a purchase use native feature set, not assumed conversion.

## Sources checked
- Official V7.01: https://www.noktadetectors.com/metal-detector/simplex-ultra/ and https://www.noktadedektor.com/dedektor/simplex-ultra/ . No earlier NG image located.
- Manufacturer service: https://www.noktadetectors.com/technical-service/
- ST boot process overview: https://community.st.com/stm32-mcus-60/faq-stm32-boot-process-37
- ST discussion about USB DFU depending on hardware configuration: https://community.st.com/stm32-mcus-60/dfu-mode-with-system-bootloader-is-not-working-while-usb-does-89
- Independent update guide: https://seriousdetecting.com/pages/firmware-updates-for-nokta-metal-detectors . General claim about bootloader surviving failed updates is not verification for NG.

## Reproduction
`python nokta_recovery_audit.py ../enc-simplex-system-application-ultra-pro-v7-01.zip -o nokta_recovery_v029.json`
`python -m unittest -v test_nokta_recovery_audit`
9 new tests PASS; original source audit completed. Previous code unchanged, prior results retained. No recursive nested archive extraction beyond outer ZIP and embedded CAB; no hardware/dynamic test.
