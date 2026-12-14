> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.194 — component validity across real factory updates

Base v0.193 SHA-256, CRC, project-rule digest and both original capture digests verified. Reuse the validated v0.191–193 decoder and v0.169 nine-byte status layout. No new USB interaction, image export, vendor executable or flash access.

## New physical evidence

Across both captures, selector 006F has 18 requests and 21 nine-byte response-shaped observations. Four responses occur in overlapping-request groups and are not uniquely paired; three have no pending request on their route; 14 have one pending request (not a proof of causal association). Four-byte unsolicited events and other shapes are counted separately. Before/after application phases report direct flags/mask 7/7 and wrapped flags/mask 3/3, apart from the following transient. No 006F observations occur in the Control Pod PID 1321 phases.

| Capture | Last CPUNET data put | Last wrapped CPUNET response | Subsequent unpaired wrapped 006F observations |
|---|---:|---:|---|
| Downgrade | 78333 | 78339 | packet 84047: status true, flags 3, mask 3 |
| Upgrade | 77169 | 77181 | packet 77193: status false, flags 1, mask 3; packet 77199: status true, flags 3, mask 3 |

CPUNET = reference body `TMTRGLN1`, file ID 2b4a (v0.191). In both captures a zero-length outgoing put at offset 263184 precedes the final observed response, whose offset is zero; do not identify this as an independently verified flash commit acknowledgment. In the upgrade session the mask's missing bits change 2 -> 0 six packet ordinals apart. Ordinals are not elapsed time; unrelated USB packets contribute to gaps. A later single-pending wrapped request also yields 3/3. Both captures end with application identity matching the selected release and full status masks. The transient is new observed evidence for the radio path, not proof of which image/physical component bit 2 represents or why the flag changes. It does not expose a device-side validation algorithm, cryptographic signature, plaintext Control Pod, or flash contents. No 006F is observed in the Control Pod update mode, so do not equate radio status with Control Pod authorization.

## Reproduction

```
python -B xterra_update_capture.py <downgrade.pcapng> <upgrade.pcapng> --component-validity -o xterra_component_validity_v194.json
python -B -m unittest -q test_xterra_component_validity test_xterra_phase_identity test_xterra_control_timeline test_xterra_update_capture test_xterra_wire_review test_xterra_inner_body_audit test_xterra_status_review
```

62 tests PASS (7 new). Existing v0.193 report reproduced byte-for-byte; new v0.194 report reproduced byte-for-byte. The new opt-in report preserves default output and contains only selected status fields, counts and file offset/packet anchors. No raw captures included. The exact upstream global standard pin was retained without another verification; full regression not run.

## Next

Manufacturer/service documentation is still required for the opaque Control Pod format or a supported device-side diagnostic acquisition. Update the existing unsent inquiry with the concrete 006F transient and the distinction between radio and Control Pod validation. No identical capture, repeated image scan or hardware modification is justified by this observation alone. Executable detection code BLOCKED; Flash read/write, installed image readback and physical detection NOT_RUN.
