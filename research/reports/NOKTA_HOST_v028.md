> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.28 — host-side dependencies and update scope
Date: 2026-11-29. Offline static audit; no vendor execution, hardware I/O or firmware modifications.

## New findings
- The original ZIP/MSI was reopened. Two actual Silicon Labs INF files report DriverVer 03/19/2014,6.7.0.0 and 06/20/2019,10.1.8.2466. The respective hardware ID inventories contain 7 and 14 distinct entries, not specific proof of a detector's USB VID/PID. The same installer supports other detector families.
- Original application XML defines FTDI_Installed and Silab_Installed with False defaults. Reviewed CIL confirms that the two Check_*_Installed methods only read those flags. MainForm_Shown starts the corresponding installers and sets each flag before WaitForExit; no ExitCode check in this method. It first calls Kill_Active_Driver_Process, which enumerates processes and may terminate the named FTDI/Silicon Labs installers. This is a host reliability issue, not a verified runtime failure.
- Reviewed ButtonProceed_Click begins the payload-transfer loop at the record offset plus 32; the outer header is interpreted by the host and is not part of that loop's payload. SendData separately writes a transport header. This does not establish that device-side checks do not exist. The Simplex branch calls the erase procedure before the transfer. The observed acknowledgement handling does not establish full post-write readback or device integrity validation.
- Method fingerprints and two actual INF inventories are recorded in nokta_host_audit_v028.json. No dynamic execution or exact detector VID/PID measurement. No keys, firmware conversion or recovered firmware.

## Public sources checked
- Official Ultra and Lite V7.01 pages: https://www.noktadetectors.com/metal-detector/simplex-ultra/ and https://www.noktadetectors.com/metal-detector/simplex-lite/ . No older image located.
- Shared board BT/Ultra and separate Lite board: https://detektory-nox.sk/kategoria/prislusenstvo-pre-detektory/nahradne-diely/diely-simplex/ . Prior evidence reconfirmed; no service provisioning procedure located. Elite board images not found in targeted searches.
- Official current driver distributions: https://www.silabs.com/software-and-tools/usb-to-uart-bridge-vcp-drivers and https://ftdichip.com/drivers/vcp-drivers/ . Do not infer that a particular detector requires a particular driver without device evidence.

## Reproduction and tests
`python nokta_host_audit.py ../enc-simplex-system-application-ultra-pro-v7-01.zip -o nokta_host_audit_v028.json` (libarchive required). The CAB extraction helper now accepts an optional member ID while retaining its original default. 8 new synthetic tests, 14 targeted existing tests, original package audit and identity reports reproduced byte-for-byte. Other unchanged tests retained, not rerun. Next decision gate: actual hardware evidence, new binary or verified service documentation, rather than repeated static scans.
