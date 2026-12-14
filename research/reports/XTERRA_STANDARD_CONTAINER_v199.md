> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.199 — standard container boundary checks

The v0.198 checkpoint and project rules were verified against the parent manifest. The test reuses the already validated capture component observer. Both private captures are read locally; each unique component must match the v0.57 reference label, size and SHA-256. No capture, raw target image, or unrelated USB payload is included in this checkpoint.

## Independent external tools and structural evidence

- `file` 5.46 (libmagic database) was actually executed in keep-going mode (`file -b -k -`) for all four unique bodies. Each returned `data`.
- The documented MCUboot image marker, also present in its ordinary encrypted container header, is `0x96f3b83d`. The MCUboot design specifies the header and TLV structures: https://docs.mcuboot.com/design.html ; encrypted image description: https://docs.mcuboot.com/encrypted_images.html .
- ST's SBSFU community documentation illustrates clear `SFU1`/`SFU2`/`SFU3` markers in its firmware header: https://community.st.com/stm32-mcus-security-36/custom-header-in-sbsfu-118474 . This example does not identify the manufacturer's bootloader or imply that all possible SBSFU configurations have these markers.
- Unlike the v0.63 ten-offset prefix-only scan, the new scan searches every byte offset in all four distinct reference-matched bodies for 11 markers: ELF, MCUboot (both byte orders), SFU1/2/3, gzip, ZIP, XZ, LZ4 frame, Zstandard. No matches occurred (2,805,792 bytes total). This excludes only the **clear tested marker sequences**, not every representation of these formats. `file` returning `data` does not prove encryption. The tool reports marker counts and bounded example offsets, not raw bytes.

| Image | Size | All 11 marker counts | libmagic |
|---|---:|---|---|
| Control Pod 1.69.0+680 | 787456 | 0 | data |
| Control Pod 1.79.0+734 | 787456 | 0 | data |
| Radio CPUAPP 3.3.4 | 967696 | 0 | data |
| Radio CPUNET 3.3.4 | 263184 | 0 | data |

## Tool availability and controls

Binwalk, Ghidra and imgtool are not installed. An attempted GitHub `git ls-remote https://github.com/ReFirmLabs/binwalk.git HEAD` returned DNS resolution failure. These tools were **not** executed; no results attributed to them. LLVM clang 17 successfully compiled the project's existing `xterra_weighted_stream.c` as a freestanding Cortex-M7 relocatable ELF object. It is not a vendor firmware image or an installed executable. The marker scanner and actual `file` correctly identified ELF/ARM, gzip and XZ positive controls. No upload to an external analysis service was made. No evidence that standard unwrapped images explain the opaque Minelab bodies. The official MCU sample corpus from v198 remains unavailable.

## Reproduction

`python -B xterra_standard_container.py DOWNGRADE.pcapng UPGRADE.pcapng --require-libmagic -o report.json`.

The report is byte-identical across two executions on the same captures and installed libmagic version. Targeted regression: `python -B -m unittest -v test_xterra_standard_container test_xterra_inner_format_probe test_xterra_update_capture test_xterra_format_holdout`: 34 tests PASS, eight new. Project rules unchanged. Full unrelated regression, exact standard pin verification, physical device I/O and firmware modification NOT_RUN.

## Next

Seek independent documented device-side format/diagnostic evidence or a distinctly new official image rather than repeating marker scans, entropy classifications or blind decompression. No algorithm, key, or detection code recovered. A future acquired MCU corpus must come from actual documented independent codebases, not a single locally compiled control object. Hardware and detection validation remain pending.
