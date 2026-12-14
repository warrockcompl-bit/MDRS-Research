> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.71 — macOS source acquired and independently inventoried (2026-11-29)

Base v0.70: 185 files, ZIP CRC clean. PROJECT_RULES.md read and unchanged. No original files modified or executed.

## Evidence
- DMG size 81,532,870; SHA-256 `06ec13d6cc0f23758feb76704bd8a069c40d923bea41fd8e3a82497c0031698a`.
- UDIF `koly` trailer, plist blkx map, GPT Apple_HFS partition, HFS+ volume header, 4096-byte allocation blocks. HFS+ catalog read using bounded inline extents and raw/zero UDIF runs; 74 file records. No external extraction tool installed. This is a targeted reader, not general HFS+ validation; code signatures not verified.
- Main app `Minelab Update Utility X Terra Pro 3.49.0+8`, size 19,552,848; SHA-256 `39ca060152c9cc02c4c54db07ced885e5fb0e64b71037227091a6077c7f9b60f`. Mach-O FAT: x86_64 10,016,992 bytes; arm64 9,509,456 bytes. Both slices contain LC_CODE_SIGNATURE (presence only) and LC_SYMTAB. Bundle identifier `com.minelab.minelab-update-utility-x-terra-pro`.
- Two `.ml3` resources each 2,019,400 bytes, exact byte equality to original Windows EXE slices recorded in xterra_reference_hashes_v051.json; original EXE SHA-256 independently verified. 1.69 SHA-256 `69433991dce83218fa9560a6138b989ba11678c612e5192e5159ffd82bf2580d`; 1.79 SHA-256 `bf0ad47dbb2bca8ef47244df61b57b7ba1b47e10af997fdb9dce837b77fb02e1`.
- llvm-objdump --macho --arch={x86_64,arm64} --syms / --private-headers: LC_SYMTAB nsyms 2951 / 1714. For each, 628 C++ text-symbol entries (547 distinct demangled names), matching multisets across architectures. Symbols are names, not proof of behavior. No recovered inner DSP.
- Named host paths include DecryptDataSource::readChunk, MuppetDeviceFilePutter::sendNextChunk, MbuAndAuroraUpdater::startUpdate, and TormentorControlPodMbuJsonBlockBuilder::loadFromJsonObject. Presence of a JSON block builder is not evidence of editable detector DSP or of a new inner decoder. Existing firmware bytes are not new.

## Next gate
Use named host symbols as cross-build references for the remaining inner-format question, prioritizing materially different behavior, not already-validated transport routines. If no new evidence of an inner decoder is present, retain BLOCKED. No physical device or user action required for this inventory. No runtime tests or code changes; preserve earlier tests. The included catalog lists file records only, not every directory; original vendor binaries are not redistributed.
