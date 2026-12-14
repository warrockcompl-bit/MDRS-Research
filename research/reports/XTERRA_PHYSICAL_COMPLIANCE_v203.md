> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.203 — physical compliance-screen evidence

Owner-supplied photograph on 2026-12-04 shows the stock X-TERRA PRO compliance display reached using the documented UI. Manual inspection of rotated/cropped photograph yields FCC Z4C-0054, MIC 001-A19879, ANATEL 21925-22-11695, IC 24927-0054, KC R-R-Tej-0054, EAC and RCM marks. Source photograph SHA-256: cb4fb2fb1fec633ee4dbdb03b35fbdcfa2e8c00111a26d00eb9be153875d99f9. The retained evidence is a contrast-adjusted crop of regulatory marks only, not a byte-identical copy of the original.

## Cross-reference
- https://fccid.io/Z4C-0054 lists Minelab's certification (2023-02-15), including internal photos. The original FCC sample PCB 5902-0366-01 and assembly 5909-0367 were previously documented in v0.185; no new board inspection was performed.
- https://fccid.io/giteki/001-A19879 mirrors a Japanese MIC construction-design certificate dated 2022-11-30, model/equipment 5902-0366. This is a match to the number displayed by the owner's device, not proof of the exact fitted PCB suffix or assembly revision. The source lists no attached documents.
- https://electric.garden/minelab-z4c/metal-detector-supporting-wireless-audio-u-0054 independently indexes the FCC application for X-TERRA PRO and its FCC/IC labeling.

## Conclusion
The owner's device displays the same radio certification identifiers as the earlier regulatory evidence. This improves the provenance link at the certification/design-family level only; a certification can cover hardware variations. Exact physical board suffix, USB hardware 3 mapping, fitted MCU, installed image identity and Control Pod format remain unverified. No new firmware image, key or executable recovered. No hardware writes or diagnostic USB commands performed. No further owner photo required for this step.

## Verification
Physical display observation PASS; photo identifiers versus FCC/MIC records PASS at certification level. Exact PCB mapping BLOCKED. Documentation-only; no code change or tests rerun. Parent rules and pin preserved, exact upstream pin not reverified. Next: independent exact-revision device-format/diagnostic evidence or paired stock-settings performance pilot.
