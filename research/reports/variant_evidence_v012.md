> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# v0.12 — variant inventory and evidence limits

Both original EXEs match the hashes in results.json. Parsing confirms two packages each, all 14 payload CRCs valid. Case-insensitive literal ASCII and UTF-16LE searches distinguish offsets inside and outside the parsed MLBF containers. See variant_inventory.json.

- Both EXEs contain TORMENTOR_MODEL_1, TORMENTOR_MODEL_2, TMTRCP01, TMTRCP02, and X-TERRA PRO 2 outside their packages. PRO contains speculativeXTerraPro2. Neither EXE contains the literal X-TERRA ELITE in either tested encoding. TMTRCP02 is not an actual component ID in any of the four packages. PRO has TMTRCP01 in both packages; Equinox has PPS2CPM1 and PPS2CPM2 in both. The second Tormentor variant's commercial model, feature set, and operational support are unknown.
- Both executables contain firmware_file_catalog.json, compatibleControlPodHardwareVersion, auroraHardwareVersion, mbuBlockIndex, cpuAppBlockIndex, cpuNetBlockIndex. These are textual metadata hints, not an extracted catalog or verified validation path. No standalone Elite payload has been recovered.
- Official PRO upgrade FAQ explicitly excludes Elite: https://usa.minelab.com/blog/article/x-terra-pro-software-upgrade . The official security/version index https://www.minelab.com/security-vulnerability lists PRO and Equinox 700/900, not an Elite update. This does not establish that an Elite package cannot exist elsewhere. Checked 2026-11-28.
- Broad ASCII search for MCU names STM32, TMS320, ATSAM, PIC32, Kinetis, Cortex-M, etc. yielded no unambiguous main MCU identification. Atsam matches are adjacent to names of languages (Qt locale data), not processor evidence. No negative assertion about physical chips follows from the search.
- New repair video candidate: https://www.youtube.com/watch?v=aG368VgUzPQ . Only title/search metadata available; no PCB markings verified. No new main MCU, ADC or transmitter topology confirmed.

Next evidence gate: genuine Elite package or legible PCB images or read-only device identification and controlled comparative measurement. No custom firmware, device access, firmware recovery, key extraction or compatibility confirmed. Original inputs unchanged; no vendor binaries included. No rerun of unaffected tests.
