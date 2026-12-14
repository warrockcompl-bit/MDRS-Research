> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.214 — conditional on-chip memory capacity bounds

The v0.213 parent SHA-256, CRC and 702 file count were verified. PROJECT_RULES.md retained. This is a new bounded capacity calculation, not a reconstruction of the installed memory layout. U700 is identified as STM32H725/VGH6 with high confidence on the reference repair-video board (v0.114); the owner's exact PCB and U700 are not independently confirmed. The two 787456-byte transported Control Pod images and host-to-device identity are established by v0.057 and v0.191. Do not equate transport length to executable size.

## Independent hardware facts
ST's STM32H725VG product page specifies 1 MiB flash and up to 564 KiB RAM. RM0468 rev 3 sections 4.2 and 4.3.4 specify one user flash bank, eight 128 KiB sectors for the 1 MiB part; separately mapped 128 KiB system flash is not additional general-purpose application storage. RAM includes separately mapped and shared regions: treating the total as a single buffer is already a generous upper bound. Consulted 2026-12-04:
- https://www.st.com/en/microcontrollers-microprocessors/stm32h725vg.html
- https://www.st.com/resource/en/reference_manual/dm00603761.pdf (pp. 152, 155, retrieved text; page screenshots requested but unavailable)
- https://docs.dirba.io/rm0468-stm32h723-733-725-735-730/04-embedded-flash-memory-flash/ (HTML cross-check)

## Arithmetic and limits
Using bytes and binary units:
- User flash: 1,048,576 B. Total nominal RAM: 577,536 B. One transported body: 787,456 B = 769 KiB.
- Two complete stored bodies: 1,574,912 B, exceeding internal user flash by 526,336 B (514 KiB), before any bootloader or settings.
- One full body exceeds total nominal internal RAM by 209,920 B (205 KiB), even before stack, runtime and fragmentation.
- Six 128 KiB sectors equal 786,432 B; the body is 1,024 B longer. If stored contiguously byte-for-byte, it spans at least seven sectors. Remaining nominal flash capacity after one body would be 261,120 B, not measured free space.

Consequently, a full untransformed two-copy internal-flash scheme and full-body internal-RAM-only staging are impossible *under those assumptions*. No dual hardware bank exists on the identified MCU variant. This does not exclude external storage, another MCU, streamed processing, compact decoded images or other layouts. No external storage capacity, active protections, actual placement or transformation has been established. The previously observed first-ACK delay is not attributed to any particular memory operation. No new firmware format, custom image acceptance, executable or performance result. No acquisition or modification of hardware, new binary scans, code changes or purchases. No software tests for this documentation-only delta; archive integrity and integer arithmetic verified. Exact pinned standard not reverified. Reopen recovery only upon new independent exact-model evidence; do not repeat this calculation or infer a flash layout from it.
