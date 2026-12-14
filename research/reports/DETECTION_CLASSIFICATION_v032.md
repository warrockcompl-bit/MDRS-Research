> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.32 — detection versus classification
Date: 2026-11-29. No physical measurements or new firmware images.

## New manufacturer evidence and implications
- Score V1.1 (2024-06-13): Deep Target Identification was added in Field mode on Score and Double Score as a fixed feature; Triple Score already shipped with that update. V1.2 (2024-09-09) makes the adjustable DT (0–6) available on Double/Triple Score; its documentation warns that higher values can reduce stability. This demonstrates software-controlled feature availability, not a confirmed conversion or a shared byte-identical image. https://www.noktadetectors.com/score-software-update/
- Legend V1.09 explicitly distinguishes audio gain from depth improvement; V1.15 describes DT and Beast mode, including unstable or absent IDs at fringe depths. V1.11 adds a way to display Bluetooth chip version through the documented menu. https://www.noktadetectors.com/the-legend-software-update/
- Simplex Ultra Target ID Depth adjusts when an ID is displayed (L/M/H); higher settings may result in unstable IDs, not necessarily detection at greater depth. Recovery Speed 1–5 trades separation for depth. Coin/Relic scales change displayed IDs for identical targets. https://device.report/manual/9832789 ; https://www.noktadetectors.com/metal-detector/simplex-ultra/
- X-Terra Pro: recovery 1–3, selectable 5/10/15 kHz in Park/Field and fixed 8 kHz in Beach, no adjustable Iron Bias. https://www.minelab.com/tech-specs/x-terra-pro/
- Vanquish 60: manufacturer FAQ explicitly says Park is slowest recovery, Field fastest, Beach intermediate; no selectable single frequency. Same name does not imply same processing in different detectors. https://www.minelab.com/faq-global/
- Acquisition: official Score/Legend release pages still advertise the same releases. Ukraine distributor mirrors the release information but links back to the manufacturer for downloads (https://noktamakro.com.ua/texpodderzhka/obnovlenie-programmnogo-obespecheniya/the-legend/). Score ZIP download failed in this environment. FCC images 7051338/5667284 not retrieved: registry HTML and metadata only, alternate device.report PDF URLs unavailable. No new custom firmware or hardware-conversion evidence.

## New classification benchmark
`python classification_bench.py data.csv baseline alternative -o result.json`
Use `classification_template.csv`. Each randomized independent placement has one row per configuration, shared scenario/trial_id and truth. Truth = nonferrous, ferrous or blank. Response = none, nonferrous, ferrous, mixed or unclassified. Fix response criteria in advance. A repeatable audio response without ID can count as unclassified; mixed is ambiguous; neither counts as a strict correct call. For an iron-adjacent coin, use truth=nonferrous and a separate scenario from a clean coin. Include blank and ferrous-only controls. Use the same fixed coil geometry, sweep rule and settings log from BENCH_PROTOCOL.md. Do not compare raw IDs between scales or select favorable test rows after collection.

Report separates signal rate, nonferrous-call rate and strict correct classification, with raw counts, Wilson intervals and paired discordant counts. For blank, signal rate is false alarm; for ferrous, nonferrous-call rate is a false nonferrous classification. Exact two-sided McNemar p values are exploratory without multiple-comparison adjustment; not proof of practical benefit. Paired placements must be independent, randomized and matched. Synthetic example is illustration only. No new code for modifying vendor firmware or talking to hardware.

## Gate
Acquire original Score/Legend ZIPs or a real normal-use trace/board photo. Without new materials there is no defensible new firmware modification result. Do not infer unlockability from user-interface features. Older modules and evidence retained unchanged except README append.
