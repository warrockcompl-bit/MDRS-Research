> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.111 — causal partial-template audit

Base v0.110. Explore early detection without removing the full FIR bank. New matched kernels use the chronological leading 50% or 75% of each nominal Gaussian template, projected orthogonally to constant and linear trends, unit-energy normalized, reversed for causal convolution. Full valid windows only; no future samples, position metadata, vendor code or new target labels. Same pinned MIS2019 SHA-256 and v0.92 axes. Thresholds fitted separately using the exact v0.92 source-soil calibration blank splits and rank rule (alpha .02). Full-bank limits reproduce v0.92. Union combines normalized responses and calibrates maximum on source blanks; resulting union scales all exactly 1. The 75% union was added after seeing initial exploratory results, explicitly post hoc. Held-soil separation within each experiment is not independent confirmation after repeated dataset reuse.

| Bank | Coins | 10cm coins | Other metals | Empty | Wood | Rock | Nominal FIR MAC/sample |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full |225/225|76/76|218/218|6/174|8/248|10/224|171 (symmetry)|
| Leading 50% |205/225|56/76|169/218|2/174|5/248|6/224|171 (general FIR)|
| Leading 75% |223/225|74/76|194/218|1/174|3/248|4/224|255 (general FIR)|
| Full + 50% |225/225|76/76|218/218|7/174|9/248|13/224|342|
| Full + 75% (post hoc) |225/225|76/76|218/218|7/174|8/248|12/224|426|

Counts mean any threshold crossing in a sweep, not confirmed target localization. Paired times refer to first alarm vs full, not actual object position. 75% alone: 144 earlier, 69 later, 10 equal among 223 common coin alarms, two losses; max extra delay 542 samples. 75% union: 144 earlier / 81 equal / zero later, median delta -2, maximum advance 24 samples, 26/76 earlier for 10 cm coins (median 0, maximum advance 20). At nominal lab 120 Hz: median gain ~17 ms overall, maximum ~200 ms; this is not Minelab timing. UnCoop blank alarms increase 6/62 to 7/62. Nominal MAC count excludes overhead, not measured CPU cycles. Union consumes ~2.49x reference multiplication count. No deployment promotion: gain is too modest, more false alarms, hardware rate/CPU unknown and no independent data.

Initial research search for independent raw inductive sweeps surfaced the same MIS2019 paper (IEEE Xplore 9112348), radar data (different modality), pulse-induction PIMD (different excitation), and additional experimental papers without verified compatible downloadable coin/adjacent-target I/Q corpus. No new download recommended based on those results. No claim of exhaustive internet search. First-connection procedure unchanged; factory DSP still inaccessible.

Reproduce: `python mis_prefix_audit.py /path/MIS2019.zip --output fresh.json`; NumPy + h5py. `python -m unittest -q test_mis_prefix_audit test_mis_spatial_audit test_mis_sample_benchmark`: 30/30 PASS (9 new + 21 existing). 5 methods x 1089 test sweeps = 5445 evaluated sweep decisions; calibration extra. Main C99 and threshold files unchanged. No vendor binaries or measurement archives distributed.
