> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.191 — real factory transfer evidence (2026-12-04)

Parent v0.190 SHA-256 verified; PROJECT_RULES.md retained. New input: two physical factory update PCAPNG captures provided by owner, not a simulated experiment. Captures contain traffic from other USB devices; original captures and component bytes are deliberately not packaged. Preserve original PCAPNGs privately. This checkpoint does not write or replay commands, run vendor software, or claim firmware readback.

## Results

`xterra_update_capture.py` reconstructs only the descriptor-scoped Minelab application/bootloader/application stream, independently for each capture. All 13,901 logical messages passed COBS, variable-width length and CRC-16 (0x1021 polynomial, init 0x1D0F) checks. 5,320 outgoing messages used the observed two-byte length format (7-bit groups, high-bit continuation). File-put payloads are reconstructed by big-endian offset and length; duplicate chunks must be identical and coverage contiguous. All six reconstructed components match the recorded size and SHA-256 of the trimmed bodies in `xterra_inner_body_v057.json`. This comparison uses the already established reference digests, not a fresh download or execution of the installer.

| Capture | Component | File ID | PID | Size | Unique chunks | Repeated chunks | SHA-256 match |
|---|---|---|---|---:|---:|---:|---|
| Downgrade | CPUAPP | 2b49 | 1320 | 967696 | 946 | 615 | PASS |
| Downgrade | CPUNET | 2b4a | 1320 | 263184 | 258 | 0 | PASS |
| Downgrade | Control Pod 1.69.0+680 | 2af8 | 1321 | 787456 | 769 | 0 | PASS |
| Upgrade | CPUAPP | 2b49 | 1320 | 967696 | 946 | 442 | PASS |
| Upgrade | CPUNET | 2b4a | 1320 | 263184 | 258 | 321 | PASS |
| Upgrade | Control Pod 1.79.0+734 | 2af8 | 1321 | 787456 | 769 | 0 | PASS |

Each unique chunk end (3946 total) occurs in a CRC-valid response with matching file ID and offset. This is offset acknowledgment coverage, not a complete temporal proof of every transaction, an installed-image readback, or flash contents. Repeated chunks may have multiple causes; not all are proven retries. Final direct version responses are `01450002a8` and `014f0002de`, consistent with the previously established version format (1.69.0+680 and 1.79.0+734). Radio bodies match the same 3.3.4 reference in both directions. The three descriptors identify the observed logical USB phases, not the exact PCB revision.

## Consequence

The host-to-device transfer carries the already recovered opaque inner bodies, not newly decoded executable code. Any further transformation required to turn these bytes into executable code would be downstream of this observed host transfer. This does not identify a cipher, key, storage format, firmware loader behavior, or prove that transformation necessarily exists. No recovery of executable detection code or change in detector performance established. The prior staging-to-wire uncertainty is now resolved for these recorded operations. Do not repeat static host staging or capture the same update again just to reconfirm identical hashes.

## Reproduction

Run in the unpacked project (Python 3.10+; no new dependencies):

```powershell
python -B xterra_update_capture.py "$HOME\Downloads\MDRS-USB\XTERRA-DOWNGRADE-20261204-095809.pcapng" "$HOME\Downloads\MDRS-USB\XTERRA-UPGRADE-20261204-100458.pcapng" -o xterra_update_capture_v191.json
python -B -m unittest test_xterra_update_capture test_xterra_wire_review test_xterra_inner_body_audit -v
```

Report contains input digests, phase counters, file IDs, component digests, acknowledgment coverage and non-personal version fields only. Decoder is scoped to the observed 1320/1321/1320 single-address sequence; rejects different layouts, conflicting descriptors, CRC/length failures and missing chunks. Tests include synthetic long frames, gap/conflict, reference mismatch and unrelated-device isolation. Not a general-purpose capture sanitizer.

## Next

New evidence priority: device-side interpretation of Control Pod body / bootloader format via service information, independent revision-matched material or passive diagnostics. Existing images already match the wire exactly; avoid another host-side crypto guess or repeated firmware installation. FLASH read/write by MDRS, hardware performance tests and installed image verification remain NOT_RUN. Exact upstream PDS v1.11.9 not rechecked in this stage; parent pin retained.
