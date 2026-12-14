> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.197 — matched-length format discrimination experiment

## Scope and reproducibility
Parent v0.196 SHA-256 and ZIP CRC verified; PROJECT_RULES.md retained exactly. Reuse the two original private USB captures and the six previously validated reference component hashes. The optional trusted in-process observer is invoked only after complete capture parsing and all reference hashes match; no component payload or unrelated USB traffic is included in this checkpoint. The default v0.191 decoder report remains byte-identical on both real captures. No device I/O, writes, or vendor program execution.

New experiment: eight distinct local x86-64 ELF executables/shared libraries (up to 8 MiB each), five compression profiles (raw DEFLATE level 6, XZ/LZMA2 preset 1, BZIP2 level 5, Brotli quality 4, LZ4 frame defaults), AES-256-CTR and deterministic SHAKE256 controls. For each compression profile use an interior 787456-byte slice, rather than detecting its container header. Each sample has 769 disjoint 1024-byte windows. Seven descriptive features: global byte chi-square, mean and 95th percentile of per-window byte chi-square, adjacent high-nibble pair chi-square, adjacent equal-byte rate, lag-one byte correlation, and bit-one rate. Eight samples per family, 56 in total. AES key/IV and SHAKE seeds are deterministic public lab values derived from each control input; they are not candidate target keys. File prefix digests, dependency versions, feature vectors and empirical min/max comparisons are stored in `xterra_format_controls_v197.json`.

| Reference family | 1.69 outside (of 7 features) | 1.79 outside (of 7 features) |
|---|---:|---:|
| AES-CTR | 2 | 3 |
| SHAKE256 | 1 | 1 |
| DEFLATE | 6 | 6 |
| XZ/LZMA2 | 0 | 0 |
| BZIP2 | 7 | 7 |
| Brotli | 6 | 7 |
| LZ4 | 6 | 6 |

**Interpretation:** XZ interior fragments can resemble both Control Pod images under these features. This does not identify XZ or prove compression. The v0.78 whole-body raw LZMA1 and LZMA2 tests were already negative for the tested settings; those negative decoder results are not superseded. AES remains consistent with a high-entropy opaque body: leave-one-source-out envelope checks on the eight known AES controls yield 0–4 misses even on true AES. The seven features are correlated, the ranges are descriptive not confidence intervals, and the same executable source contributes to all families. This is not a trained or validated classifier, statistical exclusion of a format, algorithm identification or evidence of a key. The corpus is host executable data rather than comparable ARM firmware. No new blind offset/parameter sweep is justified solely by XZ similarity.

## External tool evaluation
- EnCoD publication: https://arxiv.org/abs/2103.17059 ; accessible Zenodo record https://zenodo.org/records/5095642 contains the paper, not executable pretrained weights. No model execution; the paper supports caution about entropy alone.
- CompDec: https://github.com/AlexGustafsson/compdec ; pretrained quickstart documents seven compression classes (no encrypted/unknown class); the documented stack includes TensorFlow 2.4, unavailable here. No model execution. Treat a forced compression label on an out-of-distribution encrypted sample as inconclusive. The new small reproducible control experiment is independent and does not purport to reproduce EnCoD or CompDec.
- Binwalk/FACT not executed; no new known structure from this experiment to disassemble in Ghidra.

## Running
Python 3 with optional lab-only dependencies: `numpy cryptography brotli lz4` (no change to core runtime dependencies). Supply eight distinct sufficiently large ELF/PE source files; exact run used the file names and SHA-256 prefixes recorded in the JSON report. Reproduce in a matching Linux environment or substitute independently obtained sources and record the changed corpus. `python -B xterra_format_controls.py --capture DOWNGRADE.pcapng --capture UPGRADE.pcapng --source FILE1 --source FILE2 ... --source FILE8 -o report.json` (replace placeholders with actual paths; each source gets its own flag). Six usable controls per family minimum. No binary body output. Core regression: `python -B -m unittest test_xterra_format_controls test_xterra_update_capture test_xterra_control_timeline test_xterra_control_timing test_xterra_phase_identity test_xterra_component_validity test_xterra_wire_review test_xterra_raw_compression_probe -v` — 71 tests PASS, nine new. Optional dependency absence skips lab-specific tests, not the core observer tests. Full unrelated regression, Windows execution, hardware access, full upstream standard verification and release NOT_RUN.

## Next
Seek independent comparable **known-format MCU firmware** (documented uncompressed, compressed, encrypted examples) to reduce domain mismatch, then only use discriminative features with held-out-source validation and an abstention class. This is a new bounded investigation, not a promise of recovery. The Control Pod internal format and detection code remain BLOCKED. Service requests remain open; no new messages or purchases in this stage. No additional device update or user action needed for the offline experiment.
