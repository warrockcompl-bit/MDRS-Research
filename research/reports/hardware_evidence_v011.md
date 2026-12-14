> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.11 — radio hardware and contradictory frequency declarations

## Primary laboratory reports
- X-Terra Pro: EMC Technologies M2112041-5 V1.0, 5 July 2022, page 5 table 2-1: https://fcc.report/FCC-ID/z4c0054/6366027.pdf . Extracted text identifies Nordic nRF5340 BLE and a second transmitter range of 4–50 kHz. Parameters supplied by client, not a demonstrated range of selectable modes. PDF screenshot retrieval returned HTTP 403; text accessible. 
- Equinox 700/900: EMC Technologies M2112040-8, 4 May 2022, page 5 certificate: https://manuals.plus/m/077faab9357b3ea27e5630e120bac4f4daeadc975f012e658c67d88947d86d72.pdf . Screenshot inspected and confirms nRF5340. Models correspond to internal project names Tormentor and Platypus2, consistent with binary evidence.
- Nordic specification: https://www.nordicsemi.com/products/nrf5340/downloads (1 MiB application flash, 256 KiB network flash, Cortex-M33 dual core). Architecture: https://nrfconnectdocs.nordicsemi.com/ncs/latest/nrf/applications/nrf_audio/doc/firmware_architecture.html . This documents the SDK example, not Minelab's actual source code.
- The older X-Terra Pro 4–50 kHz declaration differs from the later 2.5–20 kHz compliance guide cited in v0.10. Reasons unknown; possible prototype/configuration/reporting differences. Neither proves simultaneous multifrequency or hardware identity. Main detector processor, AFE and TX driver remain unknown. No new PCB image or Elite binary obtained.

## Local evidence
`radio_evidence.json`: exact raw marker offsets and input hashes, derived from both original EXEs. Each has three occurrences of each of three NORDIC_BLUETOOTH labels; no literal nRF5340 found by case-insensitive ASCII search. The radio component suffixes GLA1/GLN1 are consistent with application/network roles inferred earlier. Each of four packages contains the same sized candidate images: 967904 and 263360 bytes. Network packaged image exceeds the nominal nRF5340 network flash by 1216 bytes; cannot interpret encrypted packaged size as a raw flash image. No claim that the difference equals a specific header or that it identifies a memory map.

## Decision
Radio chipset identification is supported by the test reports, independently of host markers. It does not identify the processor implementing target ID or Multi-IQ. Further work should prioritize main PCB identification and comparative measured TX waveforms, not inference from BLE firmware size. No vendor executable executed, no physical device connected, no decryption or unlock performed.
