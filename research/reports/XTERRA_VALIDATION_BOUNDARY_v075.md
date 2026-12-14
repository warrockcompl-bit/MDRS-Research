> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.75 — distinction between host container integrity and target image authorization (2026-11-29)

Base v0.74, PROJECT_RULES.md unchanged. Original DMG and extracted universal Mach-O match v0.71 SHA-256. Fresh llvm-objdump disassemblies for both architectures are byte-identical to v0.74 disassembly files. No executable launched, original modified, or device accessed.

## New static evidence
- Both macOS slices implement `mlsw::mlbv3::MainHeaderValidator::cryptoHashIsValid() const` as a constant true return, without a hash computation or comparison in that function. Each named symbol occurs once in the corresponding disassembly text; absence of a printed named caller does not exclude inlining, indirect calls or other integrity paths. This is a bounded observation about that one host function, not proof that arbitrary firmware passes validation.
- In contrast, `BlockHeaderValidator::dataCrcIsValid() const` allocates a 32768-byte buffer, reads block data through a virtual source, updates a 32-bit table-based CRC accumulator, and compares it with the block header's dataCrc field. Both compiled architectures corroborate the same behavior. This is a real integrity calculation, not a digital-signature or device authorization check. Previous MDRS CRC results remain unchanged; no need to rerun the parser or crypto guesses.
- Separate `UpgradeableComponentValidityGetter` and `UpgradeableComponentValidityCommand` callback symbols exist in the host build. Names alone do not establish the target validation algorithm, nor imply raw flash readback. No new claim about the target's secure boot, signature enforcement, or inner encryption can be made.

## Decision and next gate
The outer container checks and target-side acceptance are separate evidence gates. No evidence of a recovered executable Control Pod image or a successful modified update. Avoid further work on already-understood CRC fields and do not infer a working modification from the constant-return function. Next useful offline source would be a genuinely independent target image, service documentation, or code implementing the inner image format. Keep executable DSP and modified-image acceptance BLOCKED/UNKNOWN respectively. No code changes, unit-test reruns, or user-side experiment. Static witnesses below are not runtime tests.

## Verified instruction witnesses
- x86_64 | 0x1000aaf54 | `movb	$0x1, %al`
- x86_64 | 0x1000aaf57 | `retq`
- x86_64 | 0x1000a768d | `$0x8000`
- x86_64 | 0x1000a76ee | `callq	*0x10(%rax)`
- x86_64 | 0x1000a7719 | `shrl	$0x8`
- x86_64 | 0x1000a771c | `xorl`
- x86_64 | 0x1000a7763 | `BlockHeader7dataCrc`
- x86_64 | 0x1000a7768 | `cmpl`
- x86_64 | 0x1000a776a | `sete`
- arm64 | 0x1000b1cc0 | `mov	w0, #0x1`
- arm64 | 0x1000b1cc4 | `ret`
- arm64 | 0x1000af0d4 | `#0x8000`
- arm64 | 0x1000af120 | `blr`
- arm64 | 0x1000af130 | `ldrb`
- arm64 | 0x1000af140 | `lsr #8`
- arm64 | 0x1000af158 | `BlockHeader7dataCrc`
- arm64 | 0x1000af15c | `cmp`
- arm64 | 0x1000af160 | `cset`
