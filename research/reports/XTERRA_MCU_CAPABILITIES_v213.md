> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.213 — H725 versus H735 capabilities

Research-only delta. Existing v0.114 photographic evidence identifies U700 on a filmed reference board as STM32H725/VGH6 with high confidence, not necessarily the user's board. ST's H725VG product page lists CORDIC, FMAC, RNG and CRC but not the dedicated cryptographic accelerator. The H735VG product page explicitly lists a crypto cell, HASH and OTFDEC. The indexed excerpt of RM0468 section 1.5 confirms the CRYP availability distinction; direct PDF fetch failed. Family marketing combines variants.

Sources consulted 2026-12-04:
- https://www.st.com/en/microcontrollers-microprocessors/stm32h725vg.html
- https://www.st.com/content/st_com/en/products/microcontrollers-microprocessors/stm32-32-bit-arm-cortex-mcus/stm32-high-performance-mcus/stm32h7-series/stm32h725-735/stm32h735vg.html
- https://www.st.com/resource/en/reference_manual/dm00603761-stm32h723733-stm32h725735-and-stm32h730-value-line-advanced-armbased-32bit-mcus-stmicroelectronics.pdf#page=105 (indexed excerpt only)

Conditional on chip identification, built-in H735-class CRYP acceleration cannot be assumed for U700. This does not identify a firmware format, prove encryption, exclude software cryptography, establish another processor's role or identify a vendor update mechanism. RNG/CRC are not evidence of encryption. No change to v0.212 overlap or USB conclusions. No device commands, purchases, code changes or new binary scans. No software or hardware tests conducted for this documentation-only delta. Recovery remains blocked pending new exact-model format, code or supported diagnostic evidence. Physical performance experiments remain optional and separate.
