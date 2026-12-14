> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.170 — exact-build tunnel construction

Base v0.169 (583 files; CRC PASS). Original EXE and physical PCAPNG are the same inputs as v0.169. No execution of EXE, device I/O, native-client change, raw capture export or DSP change. PROJECT_RULES.md retained; GLOBAL_PROJECT_STANDARD.md absent.

## New evidence
The exact updater's RTTI identifies `TunnelDeviceMuppetConnection`; five vtable words link its send and receive methods to the F4 transport. Its construction path at 0x11ce3e0 assigns the three identified vtable pointers and sends two F5 control requests (42 and 44) in that order. The F4 sender constructs an outer header from the low nibble of a stored value and direction/flag bits, appends the inner address and data, then dispatches F4. The F4 receiver checks outer type, a header flag and the low-nibble value, removes two prefix bytes and handles the inner address. This is static host evidence of tunneling, not evidence that the tunnel bypasses any device security or gives access to memory. Names for individual F5 controls, the complete meanings of arguments and response fields, and physical processor identities are not established.

## Physical recording
Both F5 setup requests occur before the first solicited wrapped F4 exchange, but the second setup response (packet 132) follows the first wrapped request (packet 131). In addition 100 unsolicited wrapped messages were received before the first F5 request. Therefore the host's setup sequence is evidenced, but neither an obligatory wait for both replies nor a required initialization for all F4 traffic is established. The prior 15 named control pairs remain exact-build mappings; the final two pairs now have an evidenced common functional category (tunnel configuration), not individual semantic names. All 17 pairs have at least a functional category. There is no new readback primitive or evidence of acceptance of modified firmware.

## Reproduction and tests
`python xterra_tunnel_review.py <original-exe> <original-pcapng>` produces `xterra_tunnel_v170.json`. 36 exact instruction witnesses, five vtable words and one RTTI name checked. Prior named control and status witnesses rechecked on a private host snapshot. Two actual-input runs produced identical reports; no raw capture or identifying payloads bundled. The chronology evaluator counts requests even if unmatched and reports unmatched messages separately.

`python -m unittest -q test_xterra_tunnel_review test_xterra_status_review test_xterra_host_semantics test_xterra_session_review test_xterra_wire_review test_updater_pe test_crypto_trace`: 62 tests PASS (10 new, 52 regression), including the existing 5 width subtests. No physical standalone client test. No unchanged C99 test rerun.

## Next
Prioritize the already observed read-only identification responses and product type fields. Keep F5 configuration out of the native client until its necessity and exact behavior are validated. Executable stock image and memory readback remain unresolved. No user action for this offline iteration.
