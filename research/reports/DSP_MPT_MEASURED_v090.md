> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.90 — independent measured MPT spectral audit

Base: v0.89. Source: James Elgy et al., Zenodo record 8139157, DOI 10.5281/zenodo.8139157, CC BY 4.0. User-provided `data.zip`, published MD5 `cb816d5c40b753f29eaa9ff1ff499716` matched. Read only; no third-party scripts executed. No external raw data redistributed. 6198 ZIP entries. The source notes explicitly distinguish measurement Hz from simulation rad/s, warn that eigenvalue order is not consistent and say eigenvectors are unavailable. The 16 original top-level measurement XLSX files provide 12 coins, 4 keys, each 28 points from 119.25 to 95400 Hz. The key11 header has a known naming anomaly; three complex columns are still present. Two MAT repeat datasets each contain 10 repeat spectra for a coin; the first column matches the XLSX grid after multiplying by 1000 (kHz inferred from this exact correspondence). Do not count nested copies, simulated spectra or repeat spectra as independent objects.

## Method and result
Sum the three complex eigenvalues (trace, invariant to eigenvalue permutation) and interpolate real and imaginary parts in log Hz at 5, 8, 10 and 15 kHz. The trace is an object descriptor, not a coil channel. Compare shortest circular phase differences for 114 unordered pairs involving at least one coin. Exclude six key-key pairs. Define an illustrative near-collision as <=2 degrees at every selected frequency. No training or classification accuracy inferred. The joint metric uses maximum phase distance across selected frequencies; it presupposes matched/calibrated measurements of the same target at different frequencies.

| Selection | Pairs <=2 deg | Closest distance |
|---|---:|---:|
| 5 kHz | 2 | 1.742 deg |
| 8 kHz | 3 | 0.980 deg |
| 10 kHz | 3 | 0.640 deg |
| 15 kHz | 2 | 0.082 deg |
| 5/10/15 kHz | 0 | 2.478 deg |
| 5/8/10/15 kHz | 0 | 2.478 deg |

Maximum phase changes between log-Hz and linear-Hz interpolation: 0.104, 0.156, 0.197, 0.346 deg respectively. These are sensitivity checks, not uncertainty bounds. Smallest 15 kHz phase gap is below interpolation sensitivity; avoid treating it as a resolved difference. Repeat maximum deviation from each coin's own mean across four interpolated frequencies: 0.135 deg (1p), 0.122 deg (1 pound). Amplitude CV maximum 0.1234%. Repeat statistics are descriptive laboratory repeatability on two specimens, not independently validated classification. The measured MPT trace is rotation invariant but an actual coil response depends on orientation, coupling, target geometry, depth and soil, which are absent here. No mapping to Minelab Target ID. No evidence for simultaneous frequencies or Multi-IQ implementation. X-Terra Pro selects 5/10/15 kHz in Park/Field and 8 kHz in Beach; see https://www.minelab.com/__files/f/504717/Inst%20Manual%20X-TERRA%20PRO%20EN.pdf and https://usa.minelab.com/catalog/product/view/id/186/s/x-terra-pro/category/3716/ .

## Next evidence gate
The data cannot validate v0.89 time-domain separation, v0.87 false-alarm rates or ground compensation. For this, obtain the independent measured buried-target and empty-soil sweep dataset DOI 10.21227/dr68-9t61 accompanying DOI 10.1109/TGRS.2020.2994814. No need for additional MPT simulation archives until the sweep evidence is available. For device measurements, first record stock firmware, then same-target controlled passes with 5/10/15 kHz; do not assume scalar Target ID equals tensor trace. No firmware or hardware change; DSP recovery remains BLOCKED.

## Reproduction
Python >=3.11 with NumPy, SciPy, openpyxl. Run `python mpt_spectral_audit.py /path/to/data.zip --output results.json` (new output path). `mpt_spectral_v090.json` records all phase values, pair geometry and repeat dispersion. `python -m unittest -q test_mpt_spectral_audit test_iq_template_fit test_phase_separation_limits` passed 27 tests. No Windows/embedded or physical tests.
