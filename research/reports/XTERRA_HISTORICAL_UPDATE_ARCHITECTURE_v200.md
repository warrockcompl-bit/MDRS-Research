> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.200 — manufacturer historical update architecture evidence

## Scope
This is a research-only checkpoint, not a new parser, format identification, or modified detector firmware. v0.199 SHA-256 and all archive CRCs verified; the project rules remain unchanged. No repeated marker/entropy scan or new physical device interaction.

## New primary-source material
Prior v0.80 (`XTERRA_LOGGING_LEAD_v080.md`) recorded only an indexed excerpt of the historical Minelab patent and failed to retrieve its full text. The full English text of US7310586B2 was accessible in this stage at https://patents.google.com/patent/US7310586B2/en . Original assignee: Minelab Electronics Pty Ltd. Priority 2003-08-29; publication 2007-12-18. See description of Fig. 5 and Fig. 6, especially the paragraphs beginning “Once the computer has its program running” and “As the diagram of FIG. 5 shows”.

Paraphrased observations:
- The historical design has a dedicated memory-upgrade process for preparing a program mode, receiving code, checking a transfer checksum and restarting the detector. It explicitly contemplates device-side decryption if program data are encrypted.
- The described upgrade path writes code modules but does not read them; separate unprotected storage and separate send/get processes handle user settings and discrimination patterns.
- No cipher, usable key, X-TERRA PRO image layout, bootloader 4.23.4+81, exact hardware revision or current wire command is specified. The patent predates this product by many years. It is not proof of implementation, encryption or readout protection on the owner's detector.

## Evidence comparison
- v0.191 recovered the exact opaque component bodies from actual USB transfers, confirming that the host does not send a decoded executable. This is compatible with (but does not prove) the historical design's optional on-device decryption.
- v0.175 identified the named Windows settings-migration coordinator, with version arguments and status handling, not an arbitrary parameter buffer. No settings export command has been demonstrated. The patent's separate settings path is therefore only a historical architectural clue, not grounds for sending additional commands or modifying the detector.
- v0.196 observed approximately five seconds to the first block acknowledgment. The patent's sequence does not explain that delay uniquely; storage preparation, buffering and other mechanisms remain possible.

## Excluded leads / source refresh
- https://patents.google.com/patent/WO2025264537A1/en is assigned to Garrett Electronics, not Minelab, and is not evidence about the X-TERRA PRO.
- https://www.minelab.com/open-source identifies modified Eigen 3.3.9 for X-TERRA PRO; this was already recorded in v0.79 and is not full firmware.
- https://www.minelab.com/security-vulnerability lists 1.79.0-3.3.4 as a feature update, not a newly available image. Already researched in v0.129. No vulnerability inferred.
- https://usa.minelab.com/blog/article/x-terra-pro-software-upgrade describes continuous auto noise cancel and stock recovery; no new firmware acquired. No additional device update needed.

## Decision and next step
Independent historical documentation now available in full; exact-model independent format/diagnostic evidence remains BLOCKED. Do not equate historical design with the current device or repeat earlier statistical tests. Seek supported model-specific settings/diagnostic data export or service material that can be tied to the exact PCB and hardware revision. A separate practical route is the already implemented paired stock-setting pilot (v0.186–187), which requires real observations rather than additional synthetic data. No additional software, purchase or hardware intervention requested in this stage.

Verification: source identity and scope reviewed, parent SHA-256 and archive CRC verified. No product code changed; no new unit tests executed; hardware and full regression NOT_RUN. Exact pinned global standard not reverified.
