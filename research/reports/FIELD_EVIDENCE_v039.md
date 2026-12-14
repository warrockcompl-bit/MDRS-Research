> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.39 — field evidence and decision gate (2026-11-29)

Scope: exact three models per PROJECT_RULES.md. External observations are not MDRS measurements. No firmware or physical device changes.

## New evidence
- https://www.lovecpokladu.cz/home/porovnani-detektoru-kovu-minelab-vanquish-rady-40-a-60-od-profesionalu-10449?backlink=jo2sj%2F%2F%2F — Czech indexed article text reports approximately 10–15% greater air-test range on coins and 20% on larger objects for Vanquish 360 versus 340, and better subjective stability. Raw tables, repeated trials, coil matching and uncertainty were not inspected; no transfer to buried targets or comparison with Ultra/Pro. Model 340 is reference only. English full-page fetch failed.
- https://www.detecteur-et-detection.fr/minelab-vanquish-360-test-avis/ — indexed French article text reports responses at selected burial depths (22 cm aluminium-bronze 1 franc, 27 cm copper Double Tournois, 32 cm 25 g silver coin, 18 cm gold ring). These are author-reported observations, not verified maximum ranges. No matched competing units, repeated placement counts, soil measurements or raw observations established from retrieved text. The claim about neutral and mineralized soils does not label each table row by soil. Do not generalize the numbers or treat them as independently reproduced.
- https://www.metalldetektor-wissen.de/metalldetektoren-tests/minelab-vanquish-360/ — indexed German field experience claims adequate performance for coins and jewellery in recreational settings. No controlled quantitative comparison in retrieved text. Full-page fetch failed.
- https://www.ukdetectorist.co.uk/post/minelab-vanquish-360-review-multi-iq-simplicity-in-a-fully-waterproof-detector — review explicitly identifies missing controlled depth, separation and mode comparisons in its own evidence collection. This is not proof that no tests exist elsewhere.
- https://www.ukdetectorist.co.uk/post/metal-detectors-around-300-compared — comparative review index notes lack of robust controlled depth evidence for 360. Full-page fetch failed.

## Decision gate
The new sources justify retaining 360 in the shortlist; they do not establish a change in rank or prove a firmware bottleneck. Keep v0.35 purchase decision, with historical prices not reverified. No new package, runtime trace, measured TX waveform or RX samples. Firmware work remains blocked, and synthetic DSP gains cannot be translated to actual detector improvements.

Highest-value future physical evidence: matched factory-coil trials of all three models on nonferrous coins with clean-ground and iron-adjacent placements, plus iron-only and blank controls. Prefer a loan/demo over additional purchases. Use the existing BENCH_PROTOCOL.md and classification_bench.py, not a new parser. If a common V10X is available, repeat Pro versus 360 with that exact coil to separate coil-system effects from control-pod effects (not necessarily TX vs RX). No compulsory user action now. Stop recurring static scans until new model-specific evidence becomes available.
