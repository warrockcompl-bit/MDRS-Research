> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.36 — Vanquish 360 manual and evidence gate (2026-11-29)

## New material
Manufacturer instruction manual 4901-0536-EN-1, model-specific operating chapters for 360 and comparative specification table, hosted by a dealer:
https://www.duchymetaldetectors.co.uk/images/companies/1/images/Minelab/vanquish%2060%20series/Vanquish%20360%20User%20Manual.pdf?1769079926759=
Extracted text inspected; page screenshot requests failed. Original PDF bytes not acquired, no SHA-256 claimed. Page references are printed page numbers.
- p. 5: Park is described as using lower recovery speed; no numerical speed or comparison with other detectors is given. Beach explicitly uses automatic ground tracking in saltwater. No user-operated ground balance procedure is documented for 360. Do not equate the lack of a control with absence of ground compensation. All Metal admits iron; it is not proof of a distinct DSP implementation.
- p. 4: automatic noise cancellation at startup (five-second wait).
- p. 21–22: Cd coil disconnect, Er system error, bF low battery; restart and factory reset for system error, authorised service if unresolved.
- p. 27: 19 noise-cancel channels, 4500 mAh at 3.7 V, nominal approximately 10 h, V8X/V10X/V12X and EQX06/11/15 supported, fixed Iron Bias, no wireless audio for 360. These are documentation claims, not bench measurements.
- p. 28: factory reset restores settings, not firmware. Hold Sensitivity/Power from off until FP; automatic noise cancellation follows. Software update over supplied magnetic USB charging/data cable is explicitly documented. No proof of rollback, bootloader recovery or readable telemetry.
Official model page: https://usa.minelab.com/vanquish-360 (SKU 3820-0006). Product Downloads points to https://usa.minelab.com/product_manuals?sku=3820-0006 ; retrieved page exposes no direct update file. A client-rendered catalog may contain additional material; absence from retrieved text is not proof of nonavailability. No x60 updater bytes acquired.

## Implications
360 has factory multi-frequency and automatic Beach ground tracking but limited manual tuning. Park lower recovery speed may trade separation for depth; no controlled comparison. Add paired Park/All Metal trials with a coin near iron and blank controls to existing BENCH_PROTOCOL.md methodology when devices become available; do not equate modes or ID scales. Compare 360 and Pro on the same physical supported V10X or V12X if available, plus their stock configurations. No new parser or synthetic benchmarks needed.

## Input provenance and unchanged evidence
The supplied Pro FCC exhibit 6366015 now exists locally and matches the published hash recorded in v0.22. Its RF chip/photo content was already studied; this closes local acquisition, not a new chip identification. No repeat binary analysis: supplied Nokta ZIP and Pro EXE hashes match v0.35. Prior code and results preserved byte-for-byte; only README entry point and this report/input record added. No physical tests, runtime traces, device modifications or executable execution. Existing PASS retained, no full regression necessary for documentation-only delta.

## Decision / next gate
Keep v0.35 purchasing recommendation (Ultra default, Pro alternative, 360 lower-cost Multi-IQ). No current price recheck in this delta. No verified depth/separation winner. 360 exact firmware and model-specific PCB remain BLOCKED. Highest-value new input: vendor-published x60 update file or exact 360 PCB evidence; do not rescan old packages or infer identity from wireless sibling. No user action required now. Communicate any essential user action in uppercase, per request.
