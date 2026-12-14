> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.72 — cross-build JSON metadata dispatch and settings migration boundary (2026-11-29)

Base v0.71, PROJECT_RULES.md unchanged. DMG SHA-256 and previously extracted Mach-O SHA-256 independently matched v0.71. Disassembled both architectures with `llvm-objdump --macho --arch=<arm64|x86_64> --disassemble`. No execution, write to device, or new firmware.

## New findings
- `TormentorControlPodMbuJsonBlockBuilder::loadFromJsonObject`: arm64 0x10009229c, x86_64 0x100089910. Both check `QJsonObject::contains` for `required_bt_icd_revision`, select one of two member objects, and dispatch via its virtual method. The choice is based on the **presence** of that metadata field, not its numeric value at this dispatch point. The surrounding builder helpers include `sw_version` and `compatible_hw_versions`. Exact targets of the virtual calls are not fully resolved. This is packaging metadata dispatch; no evidence here of editable DSP settings or inner image decoding. Close this lead as an unproven route to executable DSP rather than extrapolate from the class name.
- Independent named function `TormentorRegistrar::getListOfSwVerRangeToUserSettingsVer` (arm64 0x100082cc4, x86_64 0x100079cd0) constructs a Qt list of two records containing version bounds and integer values 1 and 2; both architectures show matching constants. The semantic interpretation of the version bound bytes is not yet verified. `MbuAndAuroraUpdater::migrateSettings` is named in both builds (arm64 0x10001216c, x86_64 0x100016310). The arm64 symbol table also contains callback types for `UserSettingsRecordStorer`, `StoreUserSettingsRecordCoordinator`, and `StoreUserSettingsRecordCommand`; the disassembly references the diagnostic `Store User Settings Record`. This supports a distinct settings migration path, not evidence of a general-purpose settings editor, raw memory read, or modification of detector algorithms. Do not invoke write commands during diagnostics.

## Next gate
Determine whether settings record schema or passive diagnostics yield new evidence. Keep firmware inner decoding BLOCKED. Do not spend more time on JSON field dispatch absent a concrete new decoder reference. No hardware or additional user action necessary for this bounded analysis. No code/test changes; preserve prior results. Static witnesses below are assertions on disassembly text, not runtime tests.

## Verified instruction witnesses
- arm64 | 0x1000922bc | required_bt_icd_revision
- arm64 | 0x1000922e4 | QJsonObject8contains
- arm64 | 0x100092314 | cbz
- arm64 | 0x100092318 | #0x60
- arm64 | 0x100092328 | #0x58
- arm64 | 0x100092384 | blr
- arm64 | 0x100082d04 | str
- arm64 | 0x100082d44 | #0x2
- arm64 | 0x100082d90 | _memcpy
- arm64 | 0x1000530a0 | Store User Settings Record
- x86_64 | 0x100089923 | required_bt_icd_revision
- x86_64 | 0x10008994f | QJsonObject8contains
- x86_64 | 0x10008997a | je
- x86_64 | 0x10008997c | 0x60
- x86_64 | 0x100089999 | 0x58
- x86_64 | 0x1000899f1 | callq
- x86_64 | 0x100079cec | 0x1004c01
- x86_64 | 0x100079d18 | $0x2
- x86_64 | 0x100079d95 | _memcpy
