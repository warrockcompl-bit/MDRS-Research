> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.209 — USB PC-mode correction

## Evidence and limits
The owner reports that connecting the existing X-Terra Pro to a PC and turning it on causes the display to enter PC mode, in which ordinary detection is unavailable; unplugging USB restores ordinary operation. This is a firsthand owner observation, not an instrumented capture. The owner started the v0.208 launcher but the detector was stored and no new capture was supplied. The previous physical stimulus experiment is therefore NOT_APPLICABLE to the observed operating mode, not a negative result about telemetry.

Official update instructions (https://usa.minelab.com/x-terra-pro-software-upgrade) confirm that the display indicates PC during the first portion of a firmware update. This corroborates the existence of the mode but does not independently establish behavior for every USB host configuration. Official FAQ (https://www.minelab.com/faq-global/) states that X-TERRA PRO uses proprietary wireless audio rather than standard Bluetooth. Official specifications (https://www.minelab.com/tech-specs/x-terra-pro/) list a speaker, 3.5 mm headphone output and low latency wireless audio. These audio facts were already recorded in SWEEP_AUDIO_EVIDENCE_v047.md; they are not a new telemetry or firmware-recovery method. No supported host connection providing raw ADC/IQ while detecting has been established.

## Correction
- Both legacy live-capture entry points now print NOT_APPLICABLE and exit without starting a capture or requesting a stimulus. The paths remain for compatibility; the v0.208 procedure is marked superseded.
- Offline xterra_ordinary_probe.py still accepts schema-1 markers and returns the original transport statistics, but explicitly reports comparison ineligibility for every screen value. PC is NOT_APPLICABLE; a legacy detect marker is unverified, not proof of simultaneous detection/USB operation.
- New tests cover all four screen values and confirm neither launcher contains the previous capture invocation/prompt. Windows execution and new hardware capture NOT_RUN. No previous actual firmware-transfer output or firmware byte has been modified.

## Next evidence gate
For firmware recovery, identify an independently documented device-side format, or an exact-model supported diagnostic interface; a raw code image or new technical source can reopen this stage. No additional device, board, programmer or paid software. The existing factory USB capture path is for PC-mode communication only. Do not retry coin stimuli over USB merely to reconfirm the owner's observation. The existing optional unplugged short paired pilot (v0.205), or speaker/display recording with a phone (v0.47), can evaluate factory output, but does not yield ADC samples or editable firmware. Do not turn those measurements into a prerequisite for firmware research. No new method to obtain code was established in this correction.

Verification: 57 focused Python unittest tests passed, including 2 added test methods and their subtests. No Windows execution or full regression; inherited standard pin not independently reverified. No hardware writes or new acquisition.
