> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.78 — whole-body raw compression hypothesis (2026-11-29)

Base v0.77: 194 files, ZIP CRC clean; PROJECT_RULES.md reviewed, unchanged. No GLOBAL_PROJECT_STANDARD.md in archive. Exact-build EXE SHA-256 matches v0.57. Both reconstructed Control Pod body hashes match v0.57. Outer transform reused only as input provider; no new outer-layer research. Original executable not run, no images exported, no device access.

## New experiment
Unlike v0.63's prefix magic checks, this evaluates actual raw decoders on the entire 787456-byte body starting at byte zero. Limit decompressed output to 4 MiB; LZMA dictionary fixed at 8 MiB. LZMA1 uses lc=3, lp=0, pb=2. The LZ4 block decoder is optional and was available in the test environment. It reports corruption or insufficient destination capacity jointly. Full consumption and end-of-stream are required for DEFLATE/LZMA success; raw LZ4 success is only a candidate because no independent image checksum is established.

| Profile | 1.69 | 1.79 |
|---|---|---|
| Raw DEFLATE | rejected: invalid stored block lengths | rejected: too many length or distance symbols |
| Raw LZMA1 default properties | corrupt input | corrupt input |
| Raw LZMA2 | end marker followed by trailing data, zero output | corrupt input |
| Raw LZ4 block | corruption or insufficient output capacity | corruption or insufficient output capacity |

0/8 accepted complete image candidates. This rejects the tested whole-body codec/profile hypotheses within the stated constraints only. In particular no proof of AES, a specific cipher, absence of custom/chunked compression, unknown prefixes or different LZMA properties. Do not extrapolate LZ4 error to unbounded decoding. No recovered executable.

## Validation
`python xterra_raw_compression_probe.py <original.exe> -o xterra_raw_compression_v078.json` produces structural results only. `python -m unittest test_xterra_raw_compression_probe test_xterra_inner_format_probe test_xterra_inner_body_audit test_xterra_outer_layer -q`: 24/24 PASS (7 new tests, 17 retained regression). Python standard library except optional `lz4` (present for these results). No physical or signature tests.

## Decision
Close raw whole-body decompression branch for these exact profiles. Do not sweep offsets/properties without new format-specific evidence. Repeated public searches yielded the previously known Equinox discussion and official firmware page, no new reproducible inner decoder. Next worthwhile input remains independent service/bootloader documentation, a different relevant image or passive device trace. Inner format and DSP recovery BLOCKED; modified-image acceptance UNKNOWN. No changes to purchase recommendation.
