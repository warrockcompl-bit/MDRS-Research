> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.26 — physical component cross-check and capacity-boundary screen
Date: 2026-11-29. No installer execution, device connection or modification.

## New evidence
- FCC 2AJJ2-SIMPLEXNG internal photos, pages 3–4: https://device.report/m/38a8d5382bc71b53a79197793276c20e1edf8cc837fb2fd0bf94ed6e9eb5ed30.pdf . Viewed the page images again. The PCB is marked EVA2 and ULT; the MCU marking reads STM32F401 VBT6. ST confirms 128 KiB flash: https://estore.st.com/en/stm32f401vbt6-cpn.html . No claim that every retail revision is identical.
- Radio module shield appears marked Feasycom FSC-BT806 (page 3); exposed radio chipset on page 4 is CSR-branded. Manufacturer describes the FSC-BT806 family as CSR8670/CSR8675, Bluetooth 5.0 dual mode and A2DP etc.: https://www.feasycom.com/csr8670-csr8675-chip-bluetooth-module/ . Exact A/B variant not reliably legible; chipset variant, firmware and enabled profiles not established. This is not proof of BLE telemetry or support for arbitrary headphones. The two radio implementations are independent of the STM32 flash capacity; no evidence that the supplied BIN writes radio memory.
- Existing extracted installer INF was inspected: CP210x INF includes VID_10C4/PID_EA60 and other IDs; this is generic driver support, not an observed USB device descriptor. Actual bridge part remains unconfirmed.

## Capacity and statistics
See `nokta_layout_v026.json`, generated from the original user-supplied ZIP. SHA-256 matches v0.24. Payload 138912 B vs 131072 B flash. Minimum excess 7840 B (5.64% of payload); hypothetical 16 KiB or 32 KiB reserved flash raises this to 24224 or 40608 B respectively. Reservations are scenarios only, not bootloader measurements. Splitting at 131072 B gives entropy 7.9984633 for the prefix and 7.9767410 for the 7840 B tail. Equal-sized prefix control entropy 7.9744166. Uniform chi-square 248.10 for tail vs 277.55 for same-sized prefix (255 nominal degrees of freedom). Nine lag comparisons show descriptive absolute z below 1.78. These limited screens do not identify a special cleartext trailer, prove randomness or exclude structured/encrypted framing. The size mismatch remains unexplained. No claim of cryptographic algorithm, load address or plaintext.

## Firmware acquisition
Official Turkish download link: https://www.noktadedektor.com/wp-content/file-download/simplex-yeni-nesil/yazilim-guncelleme/enc-simplex-system-application-ultra-pro-v7-01.zip ; Iranian mirror: https://www.thunting.ir/wp-content/uploads/2024/04/enc-simplex-system-application-ultra-pro-v7-01.zip . Both link targets observed; browser tool refuses ZIP and direct requests failed DNS. Contents/hashes not verified. Official EN/TR pages still list 7.01 (2023-11-09). A third-party video discusses 7.00 vs 7.01: https://www.youtube.com/watch?v=SisFxicEaH4 ; evidence of reported earlier version, not a binary download or proof of changes. No earlier image acquired. Never substitute old Simplex+ firmware.

## Reproduction
`python nokta_layout.py ../enc-simplex-system-application-ultra-pro-v7-01.zip -o nokta_layout_v026.json`
`python -m unittest -v test_nokta_layout`
Prior modules unchanged. Next priority: actual second revision image or service documentation, not more statistical tests on this same file. No demonstrated conversion or modification.
