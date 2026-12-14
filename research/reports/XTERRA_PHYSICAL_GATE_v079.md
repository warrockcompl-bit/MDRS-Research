> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.79 — actual unit acquisition gate (2026-11-29)

User has ordered X-Terra Pro. Exact-model software modification now takes precedence over purchase comparison. Archive v0.78 CRC PASS; PROJECT_RULES reviewed. No physical unit available yet. No vendor executable run, device write or new firmware recovered.

## External-source delta
- https://www.minelab.com/security-vulnerability — current public version 1.79.0-3.3.4.
- https://www.minelab.com/open-source — Eigen 3.3.9 modifications, not entire detector firmware; previously acquired patch remains reference.
- https://www.reddit.com/r/metaldetecting/comments/1cdyp5g — earlier lead now indexed with author claiming partial Equinox 800 USB RE and intent to publish; no reproducible Pro decoder or repository acquired. Different generation.
- https://usa.minelab.com/x-terra-pro-software-upgrade — stock upgrade/downgrade and documented interruption recovery; explicitly excludes Elite. Not a guarantee for arbitrary modified images.
- https://fccid.io/ANATEL/10544-24-11695 and https://fccid.io/ANATEL/21925-22-11695 — earlier certification leads revisited, no new board images or MCU identification acquired.
- https://www.youtube.com/watch?v=aG368VgUzPQ — repair describes separation of sealed enclosure; do not open newly purchased unit.
- https://learn.microsoft.com/en-us/powershell/module/pnpdevice/get-pnpdeviceproperty and https://learn.microsoft.com/en-us/powershell/module/pnpdevice/get-pnpdevice — Windows inventory API.
- https://wiki.wireshark.org/CaptureSetup/USB — optional later USBPcap route; not required for first inventory.

## First physical gate (only after delivery)
Use factory state before changing firmware. Assemble with coil and original cable. Record visible software version if available; no reset or update. Close MUU. Run `xterra_usb_inventory.ps1` in Windows PowerShell 5.1 from extracted project directory, using ordinary execution policy. If blocked, report the error; do not change system policy. Follow three prompts: disconnected baseline, connected normal powered state, disconnected confirmation. Script uses OS inventory only, no direct device handle, firmware update or driver installation. Windows may bind an existing driver normally. Save only generated JSON; raw instance IDs are not exported. Model tokens are restricted to known manufacturer VID; count of other new USB/HID nodes is exported without identities. Unknown VID or delayed enumeration can yield INCONCLUSIVE. Association is not proof of physical firmware version, PCB revision, or bootloader role. Existing host candidates 1C6E:1320 and 1C6E:1321 from v0.69; other PIDs accepted as observations if VID matches.

## Next decisions
1. Inspect inventory and version, decide if capture of normal MUU identification traffic (without install) adds new evidence. No USBPcap install now.
2. If available, compare observed device state with existing host-side version, component and feature response analysis; never infer a write capability from a read response.
3. Establish recovery boundaries before any actual firmware experiment. Official rollback only applies to stock packages; no cross-flash or forced boot mode.
4. Keep independent source research open, but do not rerun closed parser experiments. Real DSP remains blocked, no claim of unlock or modification.

## Verification limitations
No Windows or PowerShell runtime in this environment. Script is a prepared tool, not a verified live Windows test. Archive integrity and unchanged entries checked; historical tests retained, no regression run. No device action requested until delivery.
