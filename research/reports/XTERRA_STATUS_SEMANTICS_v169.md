> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.169 — exact-build status response semantics

Base v0.168: 579 ZIP files, CRC PASS. PROJECT_RULES.md retained; GLOBAL_PROJECT_STANDARD.md absent. Static analysis of exact original EXE SHA-256 `6b4aa573cf85cd9387e84c8e0a9299c832e22d743a51ebc221fcf4b3b252907d` and existing physical capture SHA-256 `3464ff892b70fef7c92c3a377463ce7164e4964e5566e0321424f1ed0259223c`. No execution of vendor program, new device I/O, native-client or DSP change.

## New evidence
- ControlCentre's UserLoginStatusCommand typed handler RTTI at 0x26342fc is connected via callback registration and wrapper to parser 0x168cdf0. The parser initializes its object with 0x5202 and extracts three response bytes into +0xa/+0xb/+0xc. Therefore selector 0052 is identified on both observed routes; individual field meanings remain unknown. No login values or authentication material exported. No new login or session commands implemented.
- UpgradeableComponentValidityCommand handler RTTI at 0x263432c links through wrapper 0x1629980 to parser 0x168d210; it stores a nonzero boolean at +0xa, then two big-endian 32-bit fields at +0xc/+0x10. The typed UpgradeableComponentValidityGetter callback (RTTI 0x263420c) and exact log string `Received valid flags 0b%1 (valid mask: 0b%2)` establish the labels and order. The capture has both response fields equal to 7 on the direct route and 3 on the wrapped route; both statuses are true and neither mask has missing bits. These are reported component flags, not independent verification of firmware integrity, individual component identities, cryptographic authorization, secure boot policy or raw flash read capability. 60 unsolicited selector-006F messages have a different four-byte layout; do not apply the nine-byte response decoder to them.
- 15 of 17 captured request/response pairs now have exact-build command names. F5 42/44 remain unidentified; the presence of a tunnel class in the updater is insufficient to map these selectors. Named host reset, bootloader reset, settings storage and file transfer operations do not prove memory readback; no new readback primitive identified.

## Reproduction
`python xterra_status_review.py <original-exe> <original-pcapng>` produces `xterra_status_v169.json`. The host build is checked by SHA-256; the PE and disassembly see the same private snapshot. 27 additional exact instruction witnesses, three RTTI checks and the exact log label; previous 42 witnesses rechecked. Report contains no raw payloads or private identifiers. The mask difference is a diagnostic calculation, not an authorization result. Report intentionally leaves the meaning of login-status bytes and unsolicited events unresolved.

`python -m unittest -q test_xterra_status_review test_xterra_host_semantics test_xterra_session_review test_xterra_wire_review test_updater_pe test_crypto_trace`: 52 tests PASS (8 new, 44 regression), 5 width subtests PASS. Two actual-input runs produced byte-identical JSON. No tests on physical standalone Windows client performed in this release.

## Next
F5 transport control semantics and product type field interpretation remain open. Prioritize a verified host call chain or distinct evidence, not further speculative command generation. Flash readback, executable Control Pod image, device-side acceptance of modified firmware, and physical standalone exchange remain unresolved. No user action required for offline work.
