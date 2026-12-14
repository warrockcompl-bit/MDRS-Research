> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.38 — factory tuning and three-way matched benchmark
## Evidence and proposed tuning
Sources (manufacturer except manual mirror):
- https://www.minelab.com/faq-global/ — Pro 10 kHz general start, Park 2/Field 2 for difficult small targets; V8X/V10X/V12X/EQX coils for x60; Park slower, Beach alternative. No Field mode in 360.
- https://www.minelab.com/tech-specs/x-terra-pro/ — 5/10/15 kHz Park/Field, 8 kHz Beach, adjustable ground balance, recovery 1–3.
- https://www.noktadetectors.com/metal-detector/simplex-ultra/ and https://device.report/manual/9832789 — Ultra 15 kHz, recovery 1–5, Target ID Depth distinct from detection depth.
- https://www.noktadetectors.com/metal-detector-accessories/simplex-ultra-accessories/ — SX24/SX35 accessories; SX28 stock.
- https://uk.minelab.com/blog/article/inside-the-new-vanquish-360-metal-detector-what-it-offers-and-who-its-for1 — All Metal prioritises sensitivity/depth per manufacturer, fixed Iron Bias. No proof that All Metal increases physical detection depth versus Park.

Proposed initial profiles (not measured): Ultra Field for general coin search, Park recovery 4–5 for iron, lower recovery in clean soil; Pro Field 1 10 kHz general, Field 2 15 kHz small targets, Park 2 recovery 3 for iron, compare recovery 1 at 5/10 kHz in clean soil; 360 Park baseline, compare All Metal and Beach. Tune sensitivity to stable response, not equal numeric settings. Ground balance where available; document noise cancel and ground conditions. Do not raise ID Depth or audio gain and count displayed IDs or loudness as physical depth improvement. Smaller coils are candidates for separation, larger for coverage, not guaranteed deeper coin detection. Test stock first; no purchase required now.

## Three-way matched trial
Existing v0.32 classifier extended, no new parser or hardware access. Record exactly one observation per configuration per independent placement using existing classification_template.csv. Example command:
`python classification_bench.py data.csv Ultra Pro V360 -o result.json`
All configurations must share scenario, trial_id, truth; missing observations rejected rather than silently discarded. Existing two-configuration command unchanged. Three pairwise reports share the exact same placements. Do not interpret unadjusted p values as confirmatory or derive a winner from synthetic data.
Use coin at multiple recorded depths, small nonferrous target, iron-adjacent coin with measured spacing, iron-only and blank. Randomize placement and configuration order; keep geometry and sweep rule fixed. Separate factory and tuned sessions/configurations; do not optimize on evaluation placements. For Pro versus 360 repeat with same physical compatible V10X if available (not required for stock-system comparison). Use BENCH_PROTOCOL.md for independent placement and metadata. No physical measurements supplied. Firmware research remains blocked pending new model-specific evidence; no binaries or vendor device modifications. Ranking unchanged from v0.35; prices not refreshed.
