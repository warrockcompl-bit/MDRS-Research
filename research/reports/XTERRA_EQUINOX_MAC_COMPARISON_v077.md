> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.77 — Equinox macOS comparative evidence (2026-11-29)

Base: v0.76, 192 ZIP members, CRC clean; PROJECT_RULES.md read. New user-provided Equinox DMG; no application execution, firmware changes, or device communication.

## Evidence
- Equinox DMG: 83,106,438 bytes, SHA-256 `456703d3f8db223e71bedd1a25074d4e39d1ea92eeaef495c9f77d127374244b`. Bounded UDIF/HFS+ extraction (inline extents, supported run types) found 74 file records. App is Minelab Update Utility Equinox 700 900 3.49.0+6; 19,502,336 bytes; SHA-256 `57c763389302aee5afe7ccdf11f4f53324668890ac9217c2377dcbba07f3422e`. Both Mach-O slices carry code-signature load commands; cryptographic signature not checked.
- Two `.ml3` resources, each 2,807,104 bytes, MLBF magic, component count 4, versions 1.69.0+680 and 1.79.0+734. Both SHA-256 values match the Equinox Windows resources already recorded in `deep_pe.json` and `release_verification_v023.json`. No new firmware payload relative to the prior Equinox source.
- Compared defined C++ mangled names in __TEXT,__text from both macOS apps. Per architecture: Equinox 625 unique names, X-Terra 628, intersection 607, Equinox-only 18, X-Terra-only 21. Mangled overload/constructor aliases are distinct; these counts are not demangled unique function counts and not total symbol counts.
- Equinox-only names describe platform registrar, identification, model-specific authentication-related class and object-lifetime helpers. No additional named internal image decoder was identified in this difference set.
- 132 x86-64 and 136 ARM64 shared-name symbol spans match byte-for-byte. A span ends at the next defined text-symbol address (or section end), so these are not verified function boundaries. Different bytes may arise from relocations/layout; same spans do not establish identical complete runtime behavior. Selected common paths have equal span sizes, including outer DecryptDataSource::readChunk, startUpdate and sendNextChunk; several spans differ in bytes. No new independent inner decode path established.

## Decision
Close the Equinox macOS acquisition/inventory branch unless new evidence appears. Shared host implementation and distinct firmware packaging do not establish hardware equivalence, firmware interchangeability or support for Multi-IQ on X-Terra Pro. Inner Control Pod format and executable DSP remain BLOCKED. Do not repeat the symbol scan or outer-layer work. Next gate: genuinely new evidence of inner image processing, preferably model-specific diagnostic or service material. No user action required now.

Documentation-only delta. Earlier code and test results retained. Inventory and bounded comparisons are not runtime tests.
