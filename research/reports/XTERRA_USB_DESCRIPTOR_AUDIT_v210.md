> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.210 — observed USB configuration and HID report boundaries

Base v0.209: parent SHA-256, CRC (692 files) and project rules hash verified. Existing private downgrade/upgrade PCAPNG SHA-256 values match v0.191. No new device connection, device command, purchase, or firmware modification. Reused PCAPNG reader, but independently parsed previously unreported configuration and HID report descriptors from successful paired USB GET_DESCRIPTOR requests/responses. Target address is reused across modes, so responses must fall within the descriptor-defined phase of their request, and the expected 1320→1321→1320 sequence is required. String descriptors and unrelated device contents are not exported.

## Result

| Evidence | Initial PC (both sessions) | Update PID 1321 (both) | Final PC PID 1320 (both) |
|---|---|---|---|
| Device-declared number of configurations | 1 | 1 | 1 |
| Complete configuration descriptor | 41 bytes | 41 bytes | 41 bytes |
| Configuration hash | same | same | same |
| Interfaces / alternate settings | 1 / only alternate 0 | same | same |
| HID report descriptor | NOT_OBSERVED | 34 bytes | 34 bytes |
| Report descriptor hash | NOT_OBSERVED | same | same |
| HID report payloads | NOT_OBSERVED | 64 B IN and 64 B OUT | same |
| HID Feature main items | NOT_OBSERVED | none | none |

All six complete configuration descriptors have SHA-256 `dbe9fea50cd6cde0777828b68c48328fc88da63c13c45e00a0220ebe37f4c9cd`. Each declares interface 0, alternate 0, class 03 (HID), subclass/protocol 0, endpoints 0x81 and 0x01, interrupt transfer, 64-byte maximum packet, interval field 1. No CDC serial, MSC storage, DFU or alternate interface is advertised in those configurations. Four captured complete report descriptors have SHA-256 `164be808dcecb1639fdda91f33ac28593714bba168969e342af19a37bb7e4d4f`; usage page 0xFFFF, unnumbered 512-bit input and output, no Feature items. This independently agrees with the prior Windows HID capabilities (65 bytes including Windows report-ID placeholder, zero Feature bytes). Initial PC report descriptor was not captured in either session; no report-descriptor equality claim for those two phases. This does not exclude other modes not captured or custom messages on the existing HID interface. No new readback command, ADC stream, hidden setting, executable firmware, or acceptance of a modified image is established.

## Source triage

Exact model, board ID, Tormentor and protocol searches did not yield an independent Control Pod decoder. The official open-source page (https://www.minelab.com/open-source) links all listed recent models to the same Eigen diff; v0.31/README already records its scope (Memory.h), and v0.202 already records the download failure. Rechecking the actual link yielded a web retrieval error and direct DNS failure; no new diff obtained, and no new DSP evidence from it. Do not retry without a new source. The historical CTX forum report concerns Linux-based CTX hardware (https://www.findmall.com/threads/hacking-the-ctx.300783/page-3), not the photographed STM32H725 X-Terra Pro design. It does not provide an applicable decoder. No new tools or dependencies needed for this descriptor audit.

## Reproduction

```
python -B xterra_usb_descriptor_audit.py XTERRA-DOWNGRADE-20261204-095809.pcapng XTERRA-UPGRADE-20261204-100458.pcapng -o report.json
python -B -m unittest -q test_xterra_usb_descriptor_audit test_xterra_update_capture test_xterra_capture_inventory test_xterra_ordinary_probe
```

46 tests PASS, including 11 new. Actual descriptor report reproduced byte-for-byte; the original factory transfer v0.191 report also reproduced byte-for-byte. No full regression, Windows live test, or upstream standards synchronization. Existing rules unchanged. No raw captures or firmware bodies added to ZIP.

## Next

Standard advertised USB interface discovery for the captured modes is complete. A materially new device-side firmware format source, exact-model supported read-only diagnostic implementation, or new authoritative evidence is necessary to advance code recovery; do not repeat USB descriptor, entropy, or coin-over-PC checks. Existing device-only experiments are optional; no equipment acquisition. Detection executable remains BLOCKED.
