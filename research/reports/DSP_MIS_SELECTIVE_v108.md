> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.108 — causal selective periodic cancellation (rejected)

Reproduce: `python mis_selective_emi.py /path/MIS2019.zip --output fresh_selective.json`. SHA-256 check against v0.92; 1089 measured sweeps at 4.77 kHz; frozen held-soil axes and thresholds. 8 conditions, three methods, one deterministic phase per sweep (seed 108), 26,136 decisions. Synthetic projected-axis EMI; no independent dataset, measured interference or X-Terra samples. Same historical data; exploratory only. Previous C99 and thresholds unchanged.

For each signed FIR output, fit complex harmonics at periods 64 and 128 in two adjacent disjoint 128-sample historical blocks separated from current output by a 32-sample guard. Require each amplitude >= 0.5 threshold and difference <= 0.35 of the mean amplitude. Subtract predicted harmonics only when gated. No future samples; prefix invariance tested. First possible gating after 336 input samples (shortest FIR); all FIR channels eligible at 480. Fixed parameters chosen for this exploratory experiment, not derived from device measurements. Novel 96-sample tone and finite burst added. The prefix-sum implementation is an offline prototype, not an embedded memory/latency benchmark.

| Scenario | Reference /174 | Dual comb /174 | Selective /174 | Selective after sample 480 /174 |
|---|---:|---:|---:|---:|
| nominal | 6 | 2 | 6 | 6 |
| tone64 | 174 | 5 | 174 | 84 |
| tone128 | 174 | 6 | 174 | 136 |
| two tones | 174 | 11 | 174 | 158 |
| drift64to128 | 174 | 5 | 174 | 174 |
| weak64 | 82 | 3 | 76 | 53 |
| novel96 | 174 | 5 | 174 | 174 |
| burst64 | 174 | 2 | 174 | 174 |

Post-warmup counts are an analysis region, not a deployed alarm suppression rule. All 174 blank sweeps alarm before sample 480 with strong stationary interference; later residuals also fail. Selective gating activated somewhere in 117/225 clean coin sweeps, 4/174 blank sweeps; not a reliable EMI detector. Nominal first alarm exactly unchanged for all 225 coins with selective method, while dual comb first alarm within ±32 samples for 98/225, median delay 34, max 561. For tone64, reference and selective first alarm within ±32 samples in 0/225 despite all 225 sweep alarms; comb 97/225. All methods had at least one alarm near a clean alarm in all 225 coin sweeps, so that metric alone also fails to establish target origin. Clean-reference timing is only a proxy, not measured target localization. Dual comb loses one other-metal sweep alarm in each of drift and novel96. No candidate promoted.

Dual-comb magnitude for sinusoidal period P is |cos(pi*32/P) cos(pi*64/P)|: 0 at 64,128; 0.25 at 80,96; 0.433 at 192; 0.653 at 256; 1 at 32. This explains broad attenuation, including useful signal, not just periodic EMI. Periods in samples, not Hz. Unknown actual sample rate and spectrum remain blocking conditions.

External leads screened: https://github.com/xkachya/CoinTrace describes controlled-distance LDC1101 fingerprints, not buried-object I/Q sweeps; https://github.com/MarkMakies/PIMD is pulse induction with a distinct measurement modality. Neither establishes an independent validation dataset for this DSP. Official update and service pages did not identify the main processor or provide an inner DSP image. No additional downloads requested.

Tests: `python -m unittest -q test_mis_selective_emi test_mis_periodic_noise test_mis_efficient_bank test_mis_sample_benchmark test_mis_guarded_ground` — 52 PASS (11 new). Includes ideal tone cancellation, guarded startup, prefix, DC, invalid inputs, timing proxy and comb response. No modification of factory firmware or existing C99.

Next gate: freeze EMI tuning until measured disturbance traces or a justified independent data source is available; prioritize actual device identification and factory baseline upon delivery. No claim of physical detection improvement.
