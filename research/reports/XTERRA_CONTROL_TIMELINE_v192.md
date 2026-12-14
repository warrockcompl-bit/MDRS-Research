> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.192 — chronological Control Pod transfer evidence

Base v0.191 SHA-256 and project rules checked. Both original private PCAPNGs match the v0.191 input digests. No new device connection, installer run, writes, or payload export. This stage extends the established decoder rather than rescanning the opaque firmware bodies.

## Findings

Both captured PID 1321 phases contain a selector-0003 five-byte version-shaped response interpreted consistently with the application version convention as **4.23.4+81**. This is the reported update-mode version candidate, not independently verified bootloader build metadata or a proof of the physical chip. Both sessions show 769 data put/ack pairs in chronological order, contiguous from offset zero through 787456 bytes, followed by one acknowledged zero-length terminal put. No other logical messages intervene between first put completion and last acknowledgment. This strengthens v0.191's offset-membership result specifically for Control Pod, not the radio transfer. The sole subsequent logical frame in this phase is an outbound control request; the next application PID descriptor and application version response occur afterward. No explicit final acceptance response is established. ACKs do not establish flash readback, plaintext format, signature algorithm, or code execution beyond reported application version. Packet ordinal gaps are not elapsed time and include unrelated USB packets.

| Direction | Data pairs | Terminal pairs | Update-mode version candidate | First ACK packet ordinal gap |
|---|---:|---:|---|---:|
| Downgrade | 769 | 1 | 4.23.4+81 | 508 |
| Upgrade | 769 | 1 | 4.23.4+81 | 2 |

The pre-transfer shape-count maps are equal; this does not assert equal session data. The report retains only frame classification, version candidate, aggregate counters and packet ordinals. Raw unrelated traffic, session values and firmware bodies excluded.

Exact-version public searches (Minelab 4.23.4 bootloader, Tormentor 4.23.4 firmware, Minelab 4.23.4 81 X-Terra; 2026-12-04) returned no relevant independent documentation. A negative search is not proof of absence. Do not repeat host staging or identical captures. Most useful next input: a manufacturer/service description of the reported update-mode version or a revision-matched device-side format/bootloader artifact. The existing unsent service inquiry can be supplemented with the new version identifier. Code recovery remains BLOCKED; physical detection, Flash read/write and installed-image hash remain NOT_RUN.

## Reproduction

```
python -B xterra_update_capture.py <downgrade.pcapng> <upgrade.pcapng> --control-timeline -o xterra_control_timeline_v192.json
python -B -m unittest -q test_xterra_control_timeline test_xterra_update_capture test_xterra_wire_review test_xterra_inner_body_audit
```

39 tests PASS (7 new). Default report reproduced byte-for-byte against v0.191. No broad regression or exact upstream PDS recheck.
