> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.193 — reversible application/update identity evidence

Base v0.192 SHA-256, CRC, PROJECT_RULES.md and both original captures match the recorded digests. No installer run, new USB session, hardware write or private payload export. This stage uses the existing validated decoder and previously established direct command semantics (v0.168, v0.171), rather than repeating image scans.

## Findings

The new optional `--phase-identity` review correlates request and response within each descriptor phase for four existing selectors: 0003 (software version), 0014 (three unsigned big-endian product fields), 0023 (hardware version), 006E (model). It rejects missing, ambiguous, malformed or conflicting pairs, and does not report serial numbers, login values, verification codes or unrelated USB traffic. Missing fields are omitted, not assumed zero.

| Capture | Phase | PID | Software | Product tuple | Hardware | Model | Pairs |
|---|---|---|---|---|---|---|---|
| Downgrade | Before | 1320 | 1.79.0+734 | 144/74/74 | 3 | 1 | 7 |
| Downgrade | Update | 1321 | 4.23.4+81 | 145/3/3 | 3 | not observed | 5 |
| Downgrade | After | 1320 | 1.69.0+680 | 144/70/70 | 3 | 1 | 5 |
| Upgrade | Before | 1320 | 1.69.0+680 | 144/70/70 | 3 | 1 | 10 |
| Upgrade | Update | 1321 | 4.23.4+81 | 145/3/3 | 3 | not observed | 5 |
| Upgrade | After | 1320 | 1.79.0+734 | 144/74/74 | 3 | 1 | 5 |

37 chronological pairs total. Values are consistent for each corresponding software state in both sessions; the hardware response is 3 in all six phases. First product field 145 (0x0091) in PID 1321 matches the constructor constant previously associated with the host's bootloader-path selection (v0.176); first field 144 (0x0090) in PID 1320 matches the application-path reference. This is a new wire correlation, not an instruction-level proof of the live host field producer or proof of the exact MCU bootloader implementation. The last two product fields vary reversibly with reported application version on the same captured detector. This rules out interpreting them as fixed physical PCB identifiers for this unit; their actual semantics remain unknown. Hardware 3 still cannot be mapped to an exact PCB number. The report does not imply installed image readback, plaintext format, signature algorithm or recovered executable code.

## Supplement to unsent service inquiry (v0.189)

> During official X-TERRA PRO downgrade and upgrade operations, we observed USB VID 1C6E, PID 1320 in application mode and PID 1321 in update mode. Direct ProductTypeCommand returned 144/74/74 for application 1.79.0+734, 144/70/70 for application 1.69.0+680, and 145/3/3 for update-mode version 4.23.4+81. HardwareVersionCommand consistently returned 3. Could you confirm the meaning of the three product fields, whether 4.23.4+81 is the Control Pod bootloader, and identify a service reference describing the Control Pod package format or supported read-only diagnostic acquisition for this hardware revision? Is the FCC sample PCB 5902-0366-01 / assembly 5909-0367 applicable to hardware 3? No serial number or verification code is included.

No correspondence sent. New device-side format evidence remains needed; do not repeat equivalent captures or blind format scans.

## Reproduction

```
python -B xterra_update_capture.py <downgrade.pcapng> <upgrade.pcapng> --phase-identity -o xterra_phase_identity_v193.json
python -B -m unittest -q test_xterra_phase_identity test_xterra_control_timeline test_xterra_update_capture test_xterra_wire_review test_xterra_inner_body_audit
```

47 tests PASS (8 new); new report reproduced byte-for-byte; v0.192 report reproduced byte-for-byte. No full regression or upstream standard recheck. Exact code recovery BLOCKED. Physical detection, Flash read/write and installed-image readback NOT_RUN.
