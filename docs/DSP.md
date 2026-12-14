# Metal detector digital signal processing — VLF, I/Q and target separation

The original Python and C99 lab modules are **reference research implementations**, not recovered proprietary DSP. Preserve the distinction between synthetic signals, independent external measurements, and exact-device evidence.

| Topic | Main module family | Representative report |
|---|---|---|
| Ground balance and adaptive thresholds | `ground_tracking_model`, `adaptive_ground_tracking`, `robust_ground_tracking` | [Synthetic ground tracking](../research/reports/DSP_GROUND_TRACKING_v044.md) |
| Sweep detection and false-alarm calibration | `sweep_detection_experiment`, `mis_coin_benchmark`, `mis_sample_benchmark` | [Measured MIS](../research/reports/DSP_MIS_MEASURED_v091.md) |
| IQ affine calibration and phase | `iq_affine_calibration`, `iq_calibration_guard`, `phase_separation_limits` | [IQ affine](../research/reports/DSP_IQ_AFFINE_v126.md) |
| Causal stream / discontinuities | `mis_stream.c`, `mis_input.c`, `mis_stream_replay` | [C99 parity](../research/reports/DSP_MIS_C_STREAM_v093.md) |
| ADC ingress, demodulation, decimation | `xterra_pcm_ingress.c`, `xterra_ref_stream.c`, `xterra_iq_decimator.c` | [I/Q decimation](../research/reports/XTERRA_IQ_DECIMATION_v145.md) |
| Weighted QR and residual control | `xterra_qr_stream.c`, `xterra_weighted_stream.c` | [Weighted QR](../research/reports/XTERRA_WEIGHTED_QR_v136.md) |
| External MPT and FerroDSP benchmarks | `mpt_spectral_audit`, `ferrodsp_*` | [MPT](../research/reports/DSP_MPT_MEASURED_v090.md), [FerroDSP](../research/reports/DSP_FERRODSP_REFERENCE_v140.md) |

Run `python tools/run_tests.py smoke` for a selected offline test suite and `python tools/run_tests.py native` for C99 reference checks. External input datasets are separately sourced; see [data sources](DATA_SOURCES.md). The research reports include rejected alternatives and describe their statistical and numerical limitations. Do not treat successful simulation, compiler parity or measured external apparatus as validation of X-Terra Pro firmware.
