# FAQ — Minelab X-Terra Pro firmware, hardware and VLF metal detector DSP

[README](../README.md) · [Polski](../README.pl.md) · [Research evidence](../research/STATUS.md) · [Reproduction guide](REPRODUCE.md)

## For X-Terra Pro owners

### Is MDRS a Minelab firmware download, custom update or flashing tool?

No. MDRS Research publishes independent offline analysis tools, experiments and historical findings. It is not affiliated with Minelab, is not a replacement for the official Minelab Update Utility (MUU), and contains no manufacturer's firmware binaries. For normal device updates, use the [official X-Terra Pro software upgrade information](https://usa.minelab.com/x-terra-pro-software-upgrade).

### Can it unlock Multi-IQ or improve detecting depth, recovery speed or target ID?

No such capability has been demonstrated. The exact receiver-side transformation and executable detection code remain unknown. Published DSP models and controlled field-test protocols are research methods, not evidence that the stock detector has been improved. Read the [evidence matrix](../research/STATUS.md) and [measurement guide](MEASUREMENTS.md).

### Do I need to connect or disassemble a metal detector?

No. The included synthetic examples and selected Python tests run offline without a detector. The native reference tests require a compatible C compiler. Historical device observations are identified separately from synthetic experiments.

## For electronics and firmware researchers

### What is known about the update format and Control Pod?

The host-side update packaging and several transfer boundaries were characterized. That does not identify a decoded processor image, its memory mapping, or the exact receiver algorithm. Read [Firmware research](FIRMWARE.md) and the [research index](../research/INDEX.md). No proprietary images or confidential service materials are distributed.

### Is X-Terra Pro equivalent to EQUINOX, X-Terra Elite or CTX 3030?

Do not assume equivalence. Other Minelab models are comparison sources; shared components or package structures are not proof that firmware or receiver logic is interchangeable. The tested historical CTX 3030 receiver did not accept the examined X-Terra Pro bodies.

### Is STM32H7 or PCM186x hardware confirmed for all revisions?

No model-wide bill of materials has been established. External component evidence is useful but must be tied to the exact model and board revision. See the [hardware guide](HARDWARE.md). Publicly shareable documentation with clear provenance is welcome.

### Can ordinary USB/HID updates provide native I/Q detection signals?

Not demonstrated. The tested detector entered PC mode when connected by USB and returned to normal detection after disconnection. Update traffic must not be interpreted as a detection waveform.

## For DSP developers and DIY detector designers

### What reference methods are available?

Original Python and C99 experiments cover inductive sensing, I/Q processing, ground tracking, phase calibration, streaming filters, electromagnetic interference and target-related analysis. Start with the [DSP guide](DSP.md) and [tool catalog](TOOL_CATALOG.md). These methods are independent reference implementations, not Minelab source code.

### What can I run immediately?

From the project root, run `python lab/ground_tracking_model.py` using standard Python. The program outputs nine synthetic scenarios. Additional worked examples, installation commands and tests are described in [REPRODUCE.md](REPRODUCE.md).

### Can I obtain experimental datasets?

The public edition includes synthetic fixtures and selected derived statistics. The [data source register](DATA_SOURCES.md) identifies external datasets, publications and limitations; obtain original data from the respective sources under their own terms.

## For contributors

### What is the most useful first contribution?

Reproduce the offline synthetic example independently on Windows or macOS and report the exact environment and result in [issue #2](https://github.com/warrockcompl-bit/MDRS-Research/issues/2). No purchases are needed. For hardware, firmware-format or DSP research, see [issue #1](https://github.com/warrockcompl-bit/MDRS-Research/issues/1) and the [open questions](../research/OPEN_QUESTIONS.md). Report only material you are authorized to share.

### What has actually been tested?

The original release qualification and subsequent disjoint completed test modules are documented in [VALIDATION.md](VALIDATION.md) and [PUBLICATION_AUDIT.md](PUBLICATION_AUDIT.md). This is not a full historical regression, verified detector performance improvement or cross-platform device qualification.

### Is the project free to reuse?

Original project materials are MIT-licensed; see [LICENSE](../LICENSE) and [NOTICE](../NOTICE.md). Third-party works and external datasets retain their respective terms. Cite the [versioned release](https://github.com/warrockcompl-bit/MDRS-Research/releases/tag/v0.1.0) and [citation metadata](../CITATION.cff).

### Is the firmware investigation still active?

The firmware recovery effort is frozen pending new discriminating evidence. Independent replication and substantive evidence are welcome; maintenance is voluntary, and no response time, bounty or new firmware release is promised.
