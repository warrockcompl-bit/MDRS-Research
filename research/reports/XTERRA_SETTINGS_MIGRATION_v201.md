> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.201 — physical settings migration evidence

Base v0.200 SHA-256 and ZIP CRC verified. Existing private captures are the two owner-provided factory update sessions already pinned by v0.191. No new native I/O, command replay, settings modification, installer execution or raw capture export.

## New evidence
The v0.175 Windows static analysis identified the migration coordinator and version-only arguments but had not correlated selector 0069 with actual traffic. The optional `--settings-migration` review now verifies direct request/response shapes, direction, phase, target version and chronological pairing using the existing descriptor-scoped CRC-checked decoder. In the downgrade, all three pairs occur in PID 1320 before entry to PID 1321 (descriptor packet 87254):

| Request packet | Response packet | Request type | Target version | Capability byte | Status byte |
|---:|---:|---|---|---:|---:|
| 86769 | 86783 | 02 | 1.69.0 | 1 | 0 |
| 86793 | 86799 | 42 | 1.69.0 | 1 | 1 |
| 87177 | 87179 | 02 | 1.69.0 | 1 | 2 |

No direct 0069 transaction occurs in any upgrade phase or the remaining downgrade phases. This matches the version-direction gate described by v0.73. The v0.175 static host response interpretation associates status 2 with the success logging path. This is stronger evidence of a reported migration outcome, not independent proof of settings persistence. In the observed messages the outgoing requests carry only the target version; the replies carry the version, capability and status. No actual user settings, DSP coefficients, ADC samples or editable settings record were transferred in these transactions. This closes the *observed* migration flow as a demonstrated arbitrary parameter-buffer route; other interfaces are not ruled out. No crypto/format identification or executable recovery claim.

## Reproduction
```
python -B xterra_update_capture.py <downgrade.pcapng> <upgrade.pcapng> --settings-migration -o xterra_settings_migration_v201.json
python -B -m unittest -q test_xterra_settings_migration test_xterra_update_capture test_xterra_phase_identity test_xterra_control_timeline test_xterra_component_validity test_xterra_control_timing test_xterra_wire_review test_xterra_inner_body_audit
```
67 tests PASS, six new tests. The default v0.191 report reproduces byte-for-byte; optional report minus the added field equals the base report. Original capture hashes and all six component reference matches verified. No full regression or exact upstream standard recheck. Next: independent model-specific diagnostic/export evidence or physical paired stock-setting pilot; do not repeat migration analysis without new evidence. No owner action required for this stage.
