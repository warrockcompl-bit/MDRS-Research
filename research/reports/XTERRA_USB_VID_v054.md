> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.54 — registered USB vendor identity (2026-11-29)

Baseline v0.53; PROJECT_RULES.md reviewed; 156 files, ZIP CRC verified. No GLOBAL_PROJECT_STANDARD.md present. Checked prior text/code/JSON for 7278 and 1C6E: no occurrences. USB-IF vendor registry (October 28, 2026) lists MINELAB ELECTRONICS PTY LTD. as 7278 decimal = 0x1C6E. Historical July 2024 registry corroborates. Indexed table text was available; screenshot request failed (cache miss). This is a manufacturer-assigned VID, not a physical observation of X-Terra Pro. Device could present another VID depending on controller or mode. PID, interface class, descriptors and firmware revision remain unknown. Do not filter exclusively on the candidate VID before physical identification.

Sources:
- https://www.usb.org/sites/default/files/vendor_ids10282026.pdf
- https://usb.org/sites/default/files/vendor_ids073024.pdf
- https://usa.minelab.com/blog/article/x-terra-pro-software-upgrade (official normal connection; current firmware 1.79.0-3.3.4)

Next evidence gate: existing USB_EVIDENCE_v048.md procedure, actual connected X-Terra Pro with original magnetic data cable, no updater or special mode. Compare disconnected/connected inventory, redact unique instance IDs and unrelated devices. No new software needed. No further offline experiment required. No actual USB observation, firmware decryption, or modification. Documentation-only; previous code/tests unchanged, no repeated tests. Purchasing recommendation remains X-Terra Pro, independent of modifications.
