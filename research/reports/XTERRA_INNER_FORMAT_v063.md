> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.63 — bounded Control Pod format probes (2026-11-29)

Base v0.62 CRC verified; PROJECT_RULES.md unchanged. Exact original updater SHA-256 `6b4aa573cf85cd9387e84c8e0a9299c832e22d743a51ebc221fcf4b3b252907d`. Reuse existing validated outer processing only to supply input to new structural tests; both resulting body hashes match v0.57. No vendor executable launched, image bytes exported, or device accessed.

## New evidence
Each 787456-byte Control Pod body contains 98432 aligned 8-byte, 49216 aligned 16-byte, 24608 aligned 32-byte and 3076 aligned 256-byte blocks. At all four sizes no duplicate block occurs within either image, and no block of the same alignment is shared across versions. These results do not establish a cipher, mode or key; in particular lack of repeats does not exclude compression or any encryption mode on non-repeated input.

At offsets 0,16,32,64,128,256,512,1024,2048,4096 neither body has the tested ELF, MCUboot, gzip, ZIP, XZ, LZ4 frame or Zstandard magic. No candidate initial Cortex-M stack/reset pair satisfying the generic ranges in the probe was found at those offsets. This is a bounded prefix probe, not exhaustive recognition or a verified X-Terra memory map. No claim that either standard or raw compressed formats are globally excluded.

## External research
Search for Minelab MBU/cp.mbu format and FilePut descriptions found no independent reproducible X-Terra Pro decoder. Older Equinox discussion (https://www.reddit.com/r/metaldetecting/comments/1cdyp5g/) remains anecdotal and concerns another platform. Stack Exchange question https://reverseengineering.stackexchange.com/questions/23119/is-it-possible-to-reverse-engineer-a-minelab-metal-detector and linked older STM32 discussion could not be retrieved in full; do not count these as a new device-specific result.

## Reproduction and validation
`python xterra_inner_format_probe.py <original.exe> -o xterra_inner_format_v063.json`. Both reference body hashes match; exact data reports only structural aggregates. `python -m unittest test_xterra_inner_format_probe test_xterra_inner_body_audit test_xterra_outer_layer -v`: 17/17 PASS (5 new, 12 regression). No additional dependencies. No signature or bootloader-acceptance test.

## Next gate
Do not repeat prefix scans or blind crypto guesses. Remaining offline avenue: identify a materially new format reference or independently verify a downstream serialization boundary not covered by v0.60–62. If neither yields evidence, mark inner-format recovery BLOCKED pending new source or device trace. No DSP code recovered, no modification demonstrated.
