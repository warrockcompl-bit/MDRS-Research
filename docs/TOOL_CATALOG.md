# Offline research tool catalog

All entries below are original project tools, except that no third-party firmware, executable or raw capture is distributed. Some exact-build static tools require the legitimate matching external input and optional GNU binutils or libarchive. Use `--help` where provided. Never infer compatibility with an arbitrary model or release. The verified suites are described in [validation](VALIDATION.md).

## Python modules

| Source | Purpose |
|---|---|
| [`adaptive_ground_tracking.py`](../lab/adaptive_ground_tracking.py) | Synthetic target-aware I/Q baseline tracking, independent of vendor firmware. |
| [`adaptive_sweep_experiment.py`](../lab/adaptive_sweep_experiment.py) | Synthetic I/Q only. Score at t is available at t + filter delay. |
| [`analyze.py`](../lab/analyze.py) | Read-only offline inspector for observed Nokta and Minelab package formats. |
| [`bench_analysis.py`](../lab/bench_analysis.py) | Read-only analysis of repeated passive TX captures and paired detection tests. |
| [`catalog_trace.py`](../lab/catalog_trace.py) | Read-only, relocation-backed catalog string references and bounded alias trace. |
| [`classification_bench.py`](../lab/classification_bench.py) | Paired, offline evaluation of detection versus usable target classification. |
| [`compare.py`](../lab/compare.py) | Read-only comparison of validated firmware components; never writes firmware. |
| [`context_audit.py`](../lab/context_audit.py) | Read-only exact-build audit of component context and extraction prerequisites. |
| [`cross_platform.py`](../lab/cross_platform.py) | Compare observed component roles across Minelab product families, read-only. |
| [`crypto_trace.py`](../lab/crypto_trace.py) | Static, read-only audit of SHA-256 and block operations in MLBv3 data sources. |
| [`dataflow_trace.py`](../lab/dataflow_trace.py) | Bounded static verification of observed firmware-source construction paths. |
| [`deep_pe.py`](../lab/deep_pe.py) | Offline resource and Authenticode audit for the observed PE32 layout. |
| [`ferrodsp_anchor_audit.py`](../lab/ferrodsp_anchor_audit.py) | Bounded background adaptation on already filtered external RX features. |
| [`ferrodsp_background_audit.py`](../lab/ferrodsp_background_audit.py) | Reproduce the v137 external VLF background audit, not an X-Terra test. |
| [`ferrodsp_reference_regression.py`](../lab/ferrodsp_reference_regression.py) | Frozen TX-reference regression on external VLF complex envelopes (research only). |
| [`ferrodsp_session_transfer.py`](../lab/ferrodsp_session_transfer.py) | Cross-session evaluation of frozen v140 TX16 weights, on a new blank recording. |
| [`ferrodsp_target_audit.py`](../lab/ferrodsp_target_audit.py) | Experimental replay of published, already offline-filtered RX phase features. |
| [`field_pilot.py`](../lab/field_pilot.py) | Prepare a blind operator CSV and reconcile its responses with the frozen plan. |
| [`field_power.py`](../lab/field_power.py) | Compute model-based PASS probabilities for the three-stratum Recovery Speed design. |
| [`field_preflight.py`](../lab/field_preflight.py) | Check whether a fixed field plan can pass even with ideal observations. |
| [`field_recorder.py`](../lab/field_recorder.py) | Resumable, local paired field pilot; no detector communication. |
| [`field_schedule.py`](../lab/field_schedule.py) | Generate a randomized paired-trial worksheet from a frozen field plan. |
| [`field_validation.py`](../lab/field_validation.py) | Fixed-plan paired validation for physical coin/iron/blank trials (stdlib only). |
| [`ground_tracking_model.py`](../lab/ground_tracking_model.py) | Synthetic first-order I/Q baseline tracker; no vendor code or device I/O. |
| [`inner_integrity.py`](../lab/inner_integrity.py) | Read-only audit of CRC tables and metadata validation branches in exact builds. |
| [`integrity_audit.py`](../lab/integrity_audit.py) | Read-only audit of observed MLBv3 header CRCs and crypto-class evidence. |
| [`iq_affine_calibration.py`](../lab/iq_affine_calibration.py) | Offline calibration of a static affine I/Q receiver using known complex references. |
| [`iq_calibration_bench.py`](../lab/iq_calibration_bench.py) | Deterministic synthetic held-reference experiment, not hardware validation. |
| [`iq_calibration_guard.py`](../lab/iq_calibration_guard.py) | Offline, causal calibration qualification using *known* reference signals only. |
| [`iq_drift_bench.py`](../lab/iq_drift_bench.py) | Synthetic causal refresh study: not an estimate of detector drift or availability. |
| [`iq_template_fit.py`](../lab/iq_template_fit.py) | Offline complex template fitting with linear ground nuisance. |
| [`metadata_trace.py`](../lab/metadata_trace.py) | Read-only, version-specific static audit of inner metadata readers. |
| [`mis_arm_audit.py`](../lab/mis_arm_audit.py) | Audit optional freestanding stream variant; no detector communication. |
| [`mis_calibration_refresh.py`](../lab/mis_calibration_refresh.py) | Between-sweep I/Q refresh with explicit blank-ground reference. |
| [`mis_calibration_stress.py`](../lab/mis_calibration_stress.py) | Frozen v0.92 detector: phase/gain calibration stress on measured MIS2019. |
| [`mis_causal_id.py`](../lab/mis_causal_id.py) | Replay causal Target-ID anchors against frozen MIS2019 detector; no firmware access. |
| [`mis_center_audit.py`](../lab/mis_center_audit.py) | Compare optional DC-centered FIR with frozen implementation; no tuning. |
| [`mis_coin_benchmark.py`](../lab/mis_coin_benchmark.py) | Measured MIS2019 coin/empty sweep benchmark, no device access. |
| [`mis_confidence_audit.py`](../lab/mis_confidence_audit.py) | Selective causal ID audit; abstention is a display flag, not discrimination. |
| [`mis_efficient_bank.py`](../lab/mis_efficient_bank.py) | Offline compute reduction: scheduled FIRs and zero-DC three-box filters. |
| [`mis_event_audit.py`](../lab/mis_event_audit.py) | Frozen FIR event fragmentation and digitally superposed measured-shape stress test. |
| [`mis_gap_geometry.py`](../lab/mis_gap_geometry.py) | Exact all-position single-gap sensitivity on frozen C FIR, not a physical fault probability. |
| [`mis_guarded_ground.py`](../lab/mis_guarded_ground.py) | Exploratory causal ground-axis tracking using disjoint past I/Q differences. |
| [`mis_id_drift_audit.py`](../lab/mis_id_drift_audit.py) | Frozen causal ID stress: test-only phase/gain/IQ errors, no tuning or device I/O. |
| [`mis_input_audit.py`](../lab/mis_input_audit.py) | Host replay of the integration boundary, with frozen v0.92 settings. |
| [`mis_joint_margin.py`](../lab/mis_joint_margin.py) | Joint gain/phase robustness bounds for frozen MIS FIR; not device tolerances. |
| [`mis_latency_audit.py`](../lab/mis_latency_audit.py) | Exploratory causal filter alternatives; frozen source-soil split, no deployment. |
| [`mis_local_calibration.py`](../lab/mis_local_calibration.py) | Exploratory blank-only local calibration, fixed FIR, no target fitting. |
| [`mis_multifrequency_id.py`](../lab/mis_multifrequency_id.py) | Offline MIS2019 phase classification at a common single-channel alarm anchor. |
| [`mis_multigap.py`](../lab/mis_multigap.py) | Exact adversarial missing-sample count for frozen FIR with reset on each gap. |
| [`mis_numeric_audit.py`](../lab/mis_numeric_audit.py) | Frozen DSP robustness: quantization, clipping, DC offsets and missing rows. |
| [`mis_overlap_audit.py`](../lab/mis_overlap_audit.py) | Offline two-object overlap stress: no physical target positions or new hardware data. |
| [`mis_periodic_noise.py`](../lab/mis_periodic_noise.py) | Frozen-threshold stress on measured MIS2019 with synthetic periodic baseband noise. |
| [`mis_phase_margin.py`](../lab/mis_phase_margin.py) | Continuous phase-error margins for frozen FIR, no threshold selection. |
| [`mis_prefix_audit.py`](../lab/mis_prefix_audit.py) | Causal partial-template bank audit. Experimental, not a vendor DSP. |
| [`mis_rate_audit.py`](../lab/mis_rate_audit.py) | Fixed-bank sensitivity to row subsampling, not a physical sample-rate simulation. |
| [`mis_sample_benchmark.py`](../lab/mis_sample_benchmark.py) | Exploratory single-channel MIS2019 benchmark without positions or timestamps. |
| [`mis_scale_audit.py`](../lab/mis_scale_audit.py) | Held-soil filter-scale normalization, frozen decision and uncertainty audit. |
| [`mis_selective_emi.py`](../lab/mis_selective_emi.py) | Causal gated harmonic subtraction; frozen MIS2019 thresholds, exploratory. |
| [`mis_sequential_audit.py`](../lab/mis_sequential_audit.py) | Counterfactual disjoint-window frequency switching on simultaneous MIS traces. |
| [`mis_spatial_audit.py`](../lab/mis_spatial_audit.py) | Frozen FIR-bank ablation and spatial latency audit on MIS2019. |
| [`mis_stream_replay.py`](../lab/mis_stream_replay.py) | Replay frozen v0.92 settings on all MIS2019 sweeps; compile C99 host library. |
| [`mis_target_id.py`](../lab/mis_target_id.py) | Exploratory four-object identification on MIS2019, no position or device access. |
| [`mpt_orientation_bounds.py`](../lab/mpt_orientation_bounds.py) | Conditional phase bounds for measured MPT eigenvalue spectra (not coil data). |
| [`mpt_spectral_audit.py`](../lab/mpt_spectral_audit.py) | Read-only audit of measured MPT spectra (Zenodo 8139157). |
| [`native_workspace.py`](../lab/native_workspace.py) | Own temporary, synchronously used host libraries and their build files. |
| [`nokta_audit.py`](../lab/nokta_audit.py) | Read-only evidence audit of the exact Nokta V7.01 updater. No device access. |
| [`nokta_catalog_audit.py`](../lab/nokta_catalog_audit.py) | Read-only catalog provenance and relocation-backed path reference audit. |
| [`nokta_family_audit.py`](../lab/nokta_family_audit.py) | Offline comparison of the supplied Nokta generations; never executes vendor code. |
| [`nokta_host_audit.py`](../lab/nokta_host_audit.py) | Read-only inventory of Nokta host dependencies; no port or process access. |
| [`nokta_identity.py`](../lab/nokta_identity.py) | Read-only, version-pinned CLR field-reference audit. No serial or device access. |
| [`nokta_layout.py`](../lab/nokta_layout.py) | Read-only size and statistical screening; no decoding or device access. |
| [`nokta_recovery_audit.py`](../lab/nokta_recovery_audit.py) | Read-only inventory of Nokta package and version-pinned managed diagnostic text. |
| [`package_identity.py`](../lab/package_identity.py) | Read-only comparison of observed MLB package and component metadata. |
| [`package_inventory.py`](../lab/package_inventory.py) | Bounded offline ZIP inventory. Never extracts to disk or runs vendor code. |
| [`phase_separation_limits.py`](../lab/phase_separation_limits.py) | Analytical bounds, not a detector or a model of Minelab firmware. |
| [`radio_evidence.py`](../lab/radio_evidence.py) | Read-only inventory of radio-related labels and packaged component sizes. |
| [`range_sessions.py`](../lab/range_sessions.py) | Repeat the stock Recovery 2/3 pilot without overwriting earlier sessions. |
| [`robust_ground_tracking.py`](../lab/robust_ground_tracking.py) | Bounded synthetic I/Q experiment; no vendor code, no device I/O. |
| [`specimen_generalization.py`](../lab/specimen_generalization.py) | Exploratory held-specimen validation on MIS2019 and Zenodo MPT. |
| [`staging_trace.py`](../lab/staging_trace.py) | Read-only, exact-build evidence for firmware staging files and argument origins. |
| [`state_audit.py`](../lab/state_audit.py) | Read-only validation of the updater's state-name table and indexed code references. |
| [`sweep_detection_experiment.py`](../lab/sweep_detection_experiment.py) | Synthetic single-frequency I/Q sweep detection; no device I/O or vendor code. |
| [`transition_audit.py`](../lab/transition_audit.py) | Bounded static state-assignment inventory; no execution or device access. |
| [`tx_baseline.py`](../lab/tx_baseline.py) | Compare passive pickup PCM WAV captures with detector ON and OFF (offline). |
| [`tx_spectrum.py`](../lab/tx_spectrum.py) | Passive TX spectrum analysis of a PCM WAV capture; no detector I/O. |
| [`updater_pe.py`](../lab/updater_pe.py) | Read-only PE32 inspection. No execution or device access. |
| [`variant_inventory.py`](../lab/variant_inventory.py) | Read-only audit: distinguish host labels from actual packaged component IDs. |
| [`verify_arm_pipeline.py`](../lab/verify_arm_pipeline.py) | Build and inspect a relocatable Cortex-M7 candidate; never create or flash a firmware image. |
| [`xterra_adc_bridge.py`](../lab/xterra_adc_bridge.py) | Offline candidate bridge: exported PCM samples -> block-wise coherent I/Q. |
| [`xterra_adc_reference.py`](../lab/xterra_adc_reference.py) | Offline stereo PCM24 relative demodulation; no device access or Minelab protocol. |
| [`xterra_adc_reference_bench.py`](../lab/xterra_adc_reference_bench.py) | Reproducible synthetic comparison. No inferred Minelab channel mapping. |
| [`xterra_basis_audit_v131.py`](../lab/xterra_basis_audit_v131.py) | Paired host benchmark and named-output hash versus extracted v0.130. |
| [`xterra_capture_inventory.py`](../lab/xterra_capture_inventory.py) | Read-only aggregate inventory for factory updates and ordinary X-TERRA USB. |
| [`xterra_complex_pair_v150.py`](../lab/xterra_complex_pair_v150.py) | Offline two-template hypothesis test on synthetic post-demodulation IQ. |
| [`xterra_event_timing.py`](../lab/xterra_event_timing.py) | Describe observed timing and payload equality, not guessed device semantics. |
| [`xterra_format_controls.py`](../lab/xterra_format_controls.py) | Matched-length descriptive statistics for verified update bodies. |
| [`xterra_format_holdout.py`](../lab/xterra_format_holdout.py) | Evaluate the v197 descriptive format envelopes on source-held-out samples. |
| [`xterra_host_semantics.py`](../lab/xterra_host_semantics.py) | Reproduce exact-build host command identification; offline, no payload export. |
| [`xterra_identity_report.py`](../lab/xterra_identity_report.py) | Offline triage of MDRS USB inventory and optional local MUU diagnostic logs. |
| [`xterra_inventory_review.py`](../lab/xterra_inventory_review.py) | Offline intake of schema-3 inventory reports; never accesses USB or runs MUU. |
| [`xterra_iq_decimation_audit.py`](../lab/xterra_iq_decimation_audit.py) | Synthetic raw PCM24 audit; optional 4:1 filter, no factory evidence. |
| [`xterra_ordinary_probe.py`](../lab/xterra_ordinary_probe.py) | Offline analysis of legacy USB probe records; transport observations only. |
| [`xterra_pair_resolution_v149.py`](../lab/xterra_pair_resolution_v149.py) | Synthetic complex-envelope comparison of deployed FIR coefficients (not ADC/device). |
| [`xterra_phase_rank_v151.py`](../lab/xterra_phase_rank_v151.py) | Offline phase-diversity guard, not a target count estimator or firmware. |
| [`xterra_product_type_review.py`](../lab/xterra_product_type_review.py) | Exact-build product type wire layout and passive identity evidence. No USB I/O. |
| [`xterra_ref_stream_bench.py`](../lab/xterra_ref_stream_bench.py) | Re-run all 600 v0.115 scenarios against the C streaming implementation. |
| [`xterra_residual_audit_v130.py`](../lab/xterra_residual_audit_v130.py) | Reproduce the synthetic residual delta and paired native timing against v0.129. |
| [`xterra_runtime_audit.py`](../lab/xterra_runtime_audit.py) | Host CPU throughput and compiler-reported ARM stack audit, not device timing. |
| [`xterra_session_review.py`](../lab/xterra_session_review.py) | Offline structural transaction analysis of the v161 dedicated capture. |
| [`xterra_shifted_overlap.py`](../lab/xterra_shifted_overlap.py) | Exact all-byte-offset overlap of the two reference-matched Control Pod bodies. |
| [`xterra_short_fir_audit_v148.py`](../lab/xterra_short_fir_audit_v148.py) | Host-only FIR response and synthetic pulse comparison; no device evidence. |
| [`xterra_status_review.py`](../lab/xterra_status_review.py) | Exact-build static status evidence and passive capture review. No USB I/O. |
| [`xterra_tunnel_review.py`](../lab/xterra_tunnel_review.py) | Exact-build tunnel construction evidence and passive session chronology. |
| [`xterra_update_capture.py`](../lab/xterra_update_capture.py) | Offline USBPcap factory-update reconstruction; exports only aggregate evidence. |
| [`xterra_updater_identity.py`](../lab/xterra_updater_identity.py) | Compare local X-Terra Pro installer files with the analyzed releases. |
| [`xterra_usb_capture_review.py`](../lab/xterra_usb_capture_review.py) | Offline metadata-only USB capture inventory. No capture, device I/O or replay. |
| [`xterra_usb_descriptor_audit.py`](../lab/xterra_usb_descriptor_audit.py) | Offline exact-device USB descriptor audit; no raw traffic or string descriptors exported. |
| [`xterra_version_identity.py`](../lab/xterra_version_identity.py) | Offline correlate observed version suffix with preserved package labels. |
| [`xterra_version_transport.py`](../lab/xterra_version_transport.py) | Offline report-level codec and corroborated version query qualification. |
| [`xterra_weighted_decimation.py`](../lab/xterra_weighted_decimation.py) | Offline, causal weighted LS anti-alias experiment. Not factory firmware. |
| [`xterra_weighted_decimation_audit.py`](../lab/xterra_weighted_decimation_audit.py) | Synthetic replay of weighted LS; historical baseline read from v145 JSON. |
| [`xterra_weighted_replay_v147.py`](../lab/xterra_weighted_replay_v147.py) | Synthetic C99/Python aligned replay. Reuses the host-test ctypes adapter. |
| [`xterra_wire_review.py`](../lab/xterra_wire_review.py) | Offline review of a dedicated little-endian USBPcap PCAPNG session. |

## Native reference code

The C99 modules and headers implement independent DSP reference routines. They are not device firmware.

- [`mis_gap_geometry.c`](../lab/mis_gap_geometry.c)
- [`mis_input.c`](../lab/mis_input.c)
- [`mis_input.h`](../lab/mis_input.h)
- [`mis_multigap.c`](../lab/mis_multigap.c)
- [`mis_stream.c`](../lab/mis_stream.c)
- [`mis_stream.h`](../lab/mis_stream.h)
- [`test_mis_input.c`](../lab/test_mis_input.c)
- [`xterra_buffered_bench_v134.c`](../lab/xterra_buffered_bench_v134.c)
- [`xterra_iq_decimator.c`](../lab/xterra_iq_decimator.c)
- [`xterra_iq_decimator.h`](../lab/xterra_iq_decimator.h)
- [`xterra_pcm_ingress.c`](../lab/xterra_pcm_ingress.c)
- [`xterra_pcm_ingress.h`](../lab/xterra_pcm_ingress.h)
- [`xterra_qr_bench_v135.c`](../lab/xterra_qr_bench_v135.c)
- [`xterra_qr_stream.c`](../lab/xterra_qr_stream.c)
- [`xterra_qr_stream.h`](../lab/xterra_qr_stream.h)
- [`xterra_ref_pipeline.c`](../lab/xterra_ref_pipeline.c)
- [`xterra_ref_pipeline.h`](../lab/xterra_ref_pipeline.h)
- [`xterra_ref_stream.c`](../lab/xterra_ref_stream.c)
- [`xterra_ref_stream.h`](../lab/xterra_ref_stream.h)
- [`xterra_runtime_audit.c`](../lab/xterra_runtime_audit.c)
- [`xterra_runtime_delta_v129.c`](../lab/xterra_runtime_delta_v129.c)
- [`xterra_weighted_bench_v147.c`](../lab/xterra_weighted_bench_v147.c)
- [`xterra_weighted_chain.c`](../lab/xterra_weighted_chain.c)
- [`xterra_weighted_chain.h`](../lab/xterra_weighted_chain.h)
- [`xterra_weighted_scale_ab_v148.c`](../lab/xterra_weighted_scale_ab_v148.c)
- [`xterra_weighted_stream.c`](../lab/xterra_weighted_stream.c)
- [`xterra_weighted_stream.h`](../lab/xterra_weighted_stream.h)

## Late standalone research

- [Radio chronology](../research/radio_chronology/README.md) (seq405).
- [Record geometry](../research/record_geometry/README.md) (seq407).

## Historical data

See [data sources and attribution](DATA_SOURCES.md), [historical report index](../research/INDEX.md), and [how to reproduce](REPRODUCE.md).
