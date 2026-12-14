> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.43 — independent hardware source acquisition
Date: 2026-11-29. Baseline: v0.42; scope governed by PROJECT_RULES.md.

## New source leads and evidence limits
- X-Terra Pro repair video, 2025-02-11, Kazimierz Sapierzyński: https://www.youtube.com/watch?v=aG368VgUzPQ . Indexed description explicitly concerns a damaged connector/ribbon and opening the bonded housing. Video frames not retrieved or examined; no U700 identification or revision match can be claimed. Source is a lead, not verified visual evidence.
- X-Terra Elite ANATEL registration: https://fccid.io/ANATEL/10544-24-11695 . Indexed record identifies model, homologation 10544-24-11695, conformity certificate BRC-24.3144.01, issued 2025-01-16, homologated 2025-02-09, certificate validity 2027-01-16. Direct page retrieval failed (cache miss); these are indexed metadata, not independently obtained primary certificate. No internal images or BOM acquired. Search identifier can be used in ANATEL document portal; no claim that documents are public.
- Manufacturer public Elite service listing: https://parts.minelab.com/category-s/309.htm . Indexed listing enumerates mechanical and protective parts; no main PCB or schematic listed in returned result. Not proof of absence from authorized service catalog. Manufacturer battery procedure https://parts.minelab.com/category-s/314.htm gives service part 3011-0456 and describes access to battery through handle; it does not establish electronic equivalence. No disassembly needed for present research.

## Decision gates
Exact U700 part: BLOCKED. Prior STM32H723VGH6 remains tentative, not upgraded in confidence. Elite vs Pro analog population: BLOCKED. No direct comparison image or BOM. Prior v0.22 observed Pro/Equinox population differences remain valid for those samples only. No cross-flash or modification recommendation. Vanquish 360 and Nokta prior evidence retained.

Highest-value next evidence: an actual readable macro of U700 with model/revision provenance or an Elite PCB photo/assembly identifier from a repair source. A service video can be checked for frames showing the PCB, but do not infer markings from its description. If no such source becomes available, pause this hardware identity branch rather than repeat searches or enhancement of existing photos. Do not require owner to buy or open equipment. No user action needed at present. No firmware modification, physical measurements, vendor execution or change to purchase ranking.

Documentation-only delta: this report and README; all original files otherwise byte-identical; previous test results retained, not rerun. No new physical or binary-analysis results.
