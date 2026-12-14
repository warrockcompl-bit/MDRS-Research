> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.22 — comparison of FCC hardware photographs
Date: 2026-11-28.

## Primary evidence, visually inspected
- X-Terra Pro (Z4C-0054), FCC exhibit 6366015, three pages: https://fccid.io/Z4C-0054/Internal-Photos/Internal-Photos-6366015.pdf . Page 1: overall PCB and opened green housing; page 2: RF IC marked N5340 QKAAD0, U1001, adjacent J1001 and PCB antenna; page 3: both sides of board, sticker 5909-0367. Published metadata: 657684 bytes; SHA-256 6d074fa504eb62184cbf386d931ae0136457214f3bb02183e2c499f9548e1530 (reported by archive, not independently calculated): https://fccid.io/Z4C-0054/Internal-Photos/Internal-Photos-6366015 .
- Equinox 700/900 (Z4C-0054A), FCC exhibit 6258494, one page: https://fccid.io/pdf.php?id=6258494 . Both PCB sides; sticker 5909-0366; layout visibly resembles Pro. Published metadata: 231188 bytes; SHA-256 faabee68dd15a70d4891f02f109e8530ddf580e4f7c87c5501d610281373ad50 (archive-reported only): https://fccid.io/Z4C-0054A/Internal-Photos/Internal-Photos-6258494 .

## Direct comparison
- Rotate the upper image on Pro page 3 by 180 degrees to compare it with the upper Equinox image. PCB outline, main ribbon connector, many silkscreen landmarks and RF region show a close resemblance.
- Compare Pro page 1 lower image (or page 3 lower image rotated 180 degrees) with Equinox page 1 lower image. A rectangular multi-pin IC between the two large electrolytic capacitors / nearby inductor and the central populated area is present in Equinox; the corresponding Pro footprint is visibly unpopulated. This is visual evidence of different component population in the photographed certification samples. Exact designator, IC type, electrical function and relationship to Multi-IQ are not established. The samples may be preproduction or different revisions. Stickers are observed assembly markings, not verified service order numbers.
- Main detection MCU remains unreadable. No claim of same BOM, same copper layout or production-wide identity. No Elite board photograph was verified. Do not infer that adding the missing IC or flashing Equinox firmware would enable Multi-IQ.

## Independent community evidence
Geotech, https://www.geotech1.com/forums/forum/technology/tech-forum/439590-coil-rx-signal-equinox-manticore-ctx3030 , posts 12–14 (2025-10-25/26). A contributor reports NCP81155 and AO4882 in X-Terra Pro TX stage; another reports HIP2103 and AO4882 in Equinox 800 (not 700/900). These are unverified community observations; do not conflate generations or assign the missing IC based on these reports. Useful candidate parts for future identification.

## Decision
The strong claim of identical populated hardware for the photographed Pro and Equinox samples is contradicted by visible component differences. A purely software-based limitation of Multi-IQ in Pro is neither demonstrated nor ruled out by this finding. Pro vs Elite remains the best unresolved comparator. Highest-value evidence: readable Elite PCB images, matched revision/BOM, identification of the differing footprint and main MCU, and controlled passive TX measurements. No dynamic execution, physical measurements, firmware recovery or device modifications conducted. Documentation-only delta; previous code and reports unchanged.
