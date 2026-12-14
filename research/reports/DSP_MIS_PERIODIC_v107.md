> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.107 — periodic baseband disturbance rejection

## Reproduction and scope
`python mis_periodic_noise.py /path/MIS2019.zip --output fresh_periodic.json` (NumPy, h5py, SciPy). SHA-256 checked against v0.92. 1,089 measured sweeps, original held-soil axes and thresholds, no retraining. Seven methods, nominal and seven injected disturbance scenarios with two deterministic phases per sweep = 114,345 sweep decisions. Same data repeatedly used; not independent validation. No measured EMI or X-Terra samples. Tone periods are sample counts, unrelated to TX kHz or mains Hz until sample rate is known. Additive tones injected along the projected axis; strong tone amplitude chosen so reference steady-state FIR response is 1.5 times threshold, weak 0.5 times. Seed 107; phase offset pi/2. The pilot examined notch only; comb and weak conditions were exploratory extensions, not pre-registered.

Causal IIR notches Q=5 at periods 64 and 128, single and cascaded; initial state for constant first sample. Causal comb averages current and half-period delayed samples; constant first-sample prehistory; single and cascaded. No changes to existing C99. Nominal baseline exactly matches v0.92. For each method and condition record pooled and per-soil alarm counts, paired changes vs same disturbed reference, and first-alarm offset vs disturbed and clean reference. Alarm anywhere in a sweep is not target localization; in strong EMI 174/174 blank alarms for unsuppressed reference, so 225/225 coin alarms are not proof of target-specific detection.

| Condition | Reference blank alarms /174 | Dual IIR | Dual comb |
|---|---:|---:|---:|
| nominal | 6 | 2 | 2 |
| period 64 | 174 | 64–81 | 6–8 |
| period 128 | 174 | 80–82 | 7–8 |
| mismatch 72 | 174 | 174 | 4–6 |
| drift 64→128 | 174 | 174 | 6–8 |
| two tones | 174 | 36–39 | 8–9 |
| weak 64 | 80–84 | 5 | 1–2 |
| weak 128 | 53–62 | 6–7 | 1–4 |

Dual comb nominal first-alarm delay versus clean reference: median 34 samples, p95 142, worst 561; lost two other-metal sweep alarms in both mismatch phases and one under one drift phase. Dual IIR nominal median 3, worst 528 samples. Single comb64 nominal 1/174 blank, 225/225 coin and 218/218 other metal alarms, but fails against period 128 and drifting disturbance. Comb broad attenuation removes useful signal as well as interference, exact zeros only for ideal periodic inputs. Both are exploratory, no promotion. No evidence of actual Minelab disturbance frequencies or real-time feasibility. C99 frozen. New dataset search: Khan et al. (2024), DOI 10.1109/TGRS.2024.3410530, reuses Benkovac 2018 MIS/GPR data (14 objects, same conditions) and is not established as independent validation. No new measured adjacent-object data acquired. Existing Zenodo and MIS2019 retained externally.

Tests: `python -m unittest -q test_mis_periodic_noise test_mis_efficient_bank test_mis_sample_benchmark test_mis_guarded_ground` — 41 PASS, 10 new. Includes causal prefix, DC, exact cancellation, steady-state amplitude, weak tone scale, and short input. Factory firmware access and physical integration remain BLOCKED.
