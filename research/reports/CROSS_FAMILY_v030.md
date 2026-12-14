> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.30 — cross-family acquisition and evidence
Date: 2026-11-29. Documentation-only release. No vendor executable run or device accessed.

## New verified evidence
1. FCC exhibit 7051350, dated 2024-01-04, names SCORE and SCORE 2 (not Triple Score) and declares consistent PCB design, software, electric circuits, RF characteristics and form, distinguishing colour. Original one-page PDF visually checked: https://device.report/m/12b57fac61a89fdf6187a1a3d076eb216d3e621672a00b4399e486a21922e0b2.pdf . Scope: certification samples; not proof of identical provisioning or all manufacturing revisions.
2. Score V1.1 changelog: manufacturer added non-adjustable deep-target identification in Field for Score and Double Score; Triple Score shipped with that change. V1.2 (2024-09-09): pinpoint, beach and beach audio improvements all models; adjustable Deep Target Identification and Iron Filter 0 update only Double/Triple. Official page https://www.noktadetectors.com/score-software-update/ . This is evidence of model-specific software functionality, not a cross-flash or unlock procedure.
3. Legend V1.15 (2024-05-14): adjustable deep-target identification, Beast mode and second ground balance in Beast added. V1.17 (2024-10-11): improved pinpoint, beach and Iron Filter 0. https://www.noktadetectors.com/the-legend-software-update/ . This shows substantial DSP-related behaviour can change by vendor updates on that product; not evidence that such functionality is portable to Simplex.
4. Official Elite battery replacement guide identifies part 3011-0456 (https://parts.minelab.com/category-s/314.htm; indexed guide accessible, direct page fetch returned 404). Independent dealer confirms same part for Pro/Elite/Equinox 700/900 (https://www.minelab-metaldetectors.de/minelab-ersatz-akku-fuer-equinox-700-900-x-terra-pro-elite/SW10817). This supports repairability and common battery only, not mainboard identity. Public Vanquish 60-series control-panel parts list contains only O-ring and headphone cap, no mainboard (https://parts.minelab.com/category-s/317.htm).
5. Minelab public software catalogue still lists Pro/Equinox 1.79.0-3.3.4 and older x40 Vanquish 1.1; no separate Elite/new x60 entry was found: https://www.minelab.com/security-vulnerability . New series FAQ directs users to product downloads. No new binary located.

## Acquisition priority
See acquisition_v030.json. The direct official URLs were obtained by following the links on manufacturer pages. Web extraction rejected ZIP content type and container curl returned DNS resolution failure for all three. No byte-level examination, hash or authenticity claim for unacquired archives.

Priority 1: Score (model-specific feature changes), priority 2: Legend (five versions, Windows and macOS tools), priority 3: older Simplex+ (legacy comparator). Do not flash cross-model packages. Legacy Simplex+ 2.78 is explicitly non-downgradable to <=2.77 per https://www.noktadetectors.com/simplex-plus-software-update/ . This does not establish NG behaviour.

## Gate for next offline phase
Upon acquisition, inventory ZIP contents and file types, compute SHA-256, check ordinary ZIP CRC, classify host architecture and firmware envelope without executing vendor applications. Compare containers, documented versions and model identifiers with previously reviewed formats; unknown formats remain unknown. Do not assume shared updater implementation or interchangeable images.
No new plaintext, mainboard identity, verified unlock or hardware observation. Existing test results retained, no code changed and no tests rerun.
