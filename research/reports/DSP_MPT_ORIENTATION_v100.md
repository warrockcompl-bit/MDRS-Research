> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.100 — orientation uncertainty and relative phase

New evidence from previously unused real/imaginary MPT eigenvalue ranges in user-supplied Zenodo 8139157, verified MD5. Same 16 measured objects; 114 coin-involving pairs. No classifier fitting, threshold tuning or change to C99/firmware. The phase of the trace agrees with v0.90 to 2.85e-14 degrees.

## Method and limitations
The real and imaginary parts of a symmetric MPT have independent eigenbases; their eigenvalues need not be paired as complex eigenvalues. For an idealized co-directional unit field u, the scalar response u^T M u has real and imaginary components between the respective extremal eigenvalues (Rayleigh quotients). This gives an outer rectangle in the complex plane. Its phase arc is bounded by its corners unless it contains zero, in which case phase is unconstrained. Interpolate sorted real/imaginary eigenvalues separately in log frequency; the bounds are conditional on that interpolation, not certified bounds between measured frequencies. No simultaneous diagonalization assumed. Test with independent randomized real/imaginary eigenbases. The rectangle is generally wider than the actual directional locus; overlap only means not excluded by these bounds, not a proven collision. Orientation may be correlated across frequencies; this screen ignores that constraint. Actual DD coil TX/RX geometry and nonuniform fields are not captured. The full MPT trace is not a demonstrated observable on the X-Terra Pro.

| Modes | Trace overlap at +/-1 deg | Outer orientation overlap at +/-1 deg | Outer orientation overlap without added phase error |
|---|---:|---:|---:|
| 5 kHz | 2 | 98 | 93 |
| 15 kHz | 2 | 104 | 104 |
| 5/15 kHz | 0 | 97 | 92 |
| all four | 0 | 96 | 91 |

Median outer arc width: 87.16 degrees at 5 kHz, 85.08 at 15 kHz. These are conservative bounds, not measured rotation-induced variation.

## Relative phase
Delta = phase(15 kHz) - phase(5 kHz) modulo 360 cancels an identical additive phase offset at both frequencies. With separate bounded errors +/-e in each channel for each object, the error in Delta is at most 2e; two objects' uncertainty intervals may overlap at circular gap <=4e. At e=1 degree, 26/114 pairs overlap (vs 0 for absolute two-channel trace phases with known common phase); at e=2, 51/114; at e=5, 92/114. Closest relative gap 0.16045 degrees. These are trace-only calculations, not combined with orientation bounds. Cancellation does not cover frequency-dependent phase offsets or coil movement. Reject relative phase alone as a replacement for absolute phase. No tuning or classifier promotion.

Sources: https://zenodo.org/records/8139157 ; https://doi.org/10.1002/mma.5830 (real/imaginary eigenvalue invariance). Replay: `python mpt_orientation_bounds.py /path/data.zip --output report.json`. Tests: `python -m unittest -q test_mpt_orientation_bounds test_mpt_spectral_audit test_specimen_generalization` (24 PASS). Independent numerical enclosure test: 100 independent tensor pairs x 100 orientations. No new MIS experiments, device tests or hardware evidence. Next: actual measured directional responses across factory frequencies and known orientations or independent specimens; don't tune classification on the same 16 objects. DSP access BLOCKED.
