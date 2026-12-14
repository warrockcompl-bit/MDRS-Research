> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.76 — component status versus image authorization (2026-11-29)

Base v0.75: 191 files, ZIP CRC clean; PROJECT_RULES.md reviewed, unchanged; no GLOBAL_PROJECT_STANDARD.md present. Original EXE, DMG and extracted Mach-O hashes match earlier reports. Fresh llvm-objdump disassembly of both macOS architectures matches v0.75 byte-for-byte. No application execution, device access or original modifications.

## New static evidence
- Both builds contain log paths explicitly attributed to AuroraComponentUpdater: requesting upgradeable-component validity after login, failure to retrieve it, and checking validity. In the inspected callback, both builds test two 32-bit input values using a mask-subset predicate. The failure branch emits `Firmware update failed. Component flags are invalid after update.` This is a real host status decision, not a cryptographic signature calculation. The semantic identities of individual bits are unknown.
- A separate callback logs `CHECKING VALIDITY`, compares two 32-bit values stored in a host object, and on the equal branch calls MbuAndAuroraUpdater::establishConnection and then indicateUpgrade. This establishes another host decision point, not the source or meaning of the values, a device-side validation algorithm, or authorization of modified firmware.
- Consequently do not infer from v0.75's constant-return main-header hash method that validation is absent. Nor infer from the Aurora flags that the Control Pod DSP is digitally signed. Keep these distinct.

## Independent source search
- https://support.minelab.eu/pl/kb and https://support.minelab.eu/en-GB/kb/articles/guides-2: newly recorded official European support index and X-Terra Pro guide listing (last updated 20 Feb 2026). Indexed content lists public user guides, including a Polish getting-started guide, not executable service firmware. Direct fetch returned cache miss. No authenticated access attempted.
- https://parts.minelab.com/register.php: service-parts category listing includes X-Terra Pro. No public X-Terra Pro inner image was obtained. Direct fetch returned cache miss.
- https://www.minelab.com/security-vulnerability and https://usa.minelab.com/x-terra-pro-software-upgrade still list 1.79.0-3.3.4. Manufacturer recovery applies to normal update interruption, not arbitrary modifications. Older Equinox community threads are not proof for X-Terra Pro. No new public decoder or independent executable image located in searches for MBU, service firmware, dumps or reverse engineering. Search negative is not proof of nonexistence.

## Next gate
Avoid further iterations on host status flags, standard Qt or transport without new evidence. Strongest blocker remains the opaque 787456-byte Control Pod body. Next useful input is a genuinely different image, documented service/debug interface or passive device trace. No firmware modification, new physical observation, signature validation, or recovered DSP. Keep inner decoding BLOCKED and modified-image acceptance UNKNOWN. No source-code changes, no reruns of unrelated unit tests.

## Verified static witnesses
- arm64 | 0x100040700 | `attempting upgradeable component validity get after log in`
- arm64 | 0x100045a34 | `failed upgradeable component validity get`
- arm64 | 0x100045c7c | `checking upgradeable component validity`
- arm64 | 0x100045cdc | `bics`
- arm64 | 0x100045ce0 | `b.ne`
- arm64 | 0x100045d3c | `Component flags are invalid after update`
- arm64 | 0x10005e058 | `CHECKING VALIDITY`
- arm64 | 0x10005e0c0 | `cmp`
- arm64 | 0x10005e0c4 | `b.ne`
- arm64 | 0x10005e0fc | `indicateUpgrade`
- x86_64 | 0x10003edb2 | `attempting upgradeable component validity get after log in`
- x86_64 | 0x1000435ff | `failed upgradeable component validity get`
- x86_64 | 0x1000437fb | `checking upgradeable component validity`
- x86_64 | 0x10004385b | `notl`
- x86_64 | 0x10004385e | `testl`
- x86_64 | 0x100043861 | `jne`
- x86_64 | 0x1000438b3 | `Component flags are invalid after update`
- x86_64 | 0x1000593b0 | `CHECKING VALIDITY`
- x86_64 | 0x10005942f | `cmpl`
- x86_64 | 0x100059436 | `jne`
- x86_64 | 0x10005946c | `indicateUpgrade`
