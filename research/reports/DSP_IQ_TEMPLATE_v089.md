> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.89 — complex template estimation with ground nuisance
Base v0.88. PROJECT_RULES reviewed; no GLOBAL_PROJECT_STANDARD in archive. No new firmware, no device contact or writes. Objective: determine whether known isolated-target shapes permit joint complex-amplitude estimation when the ground has an unknown constant and linear trend. This is an estimator given known templates, not an object detector, not a repeat of the v0.87 generator.

## Independent data lead
https://zenodo.org/records/8139157 (DOI 10.5281/zenodo.8139157, CC BY 4.0): Elgy et al., 2023, accompanying data includes real-object measurements from University of Manchester plus computational data and code. data.zip 329.3 MB, published MD5 cb816d5c40b753f29eaa9ff1ff499716. A bounded HTTPS HEAD attempt failed at DNS resolution in the execution environment; no bytes acquired or verified. Not established as time-domain sweeps, X-Terra Pro data, or ground controls. Spectral tensor measurements cannot substitute for the missing coil response and calibrated temporal I/Q. IEEE DataPort lead remains outstanding. Do not repeat these requests without a changed acquisition route.

## Algorithm
For N complex samples y = H a + G b + e, H contains one or two known real target envelope columns; G spans a constant and centered linear trend. QR projects away G, then SVD of projected H estimates the complex coefficients jointly. Reject numerical rank deficiency and excessive singular-value condition ratio (default 100, engineering screening heuristic, not a physical threshold). For each coefficient the l2 norm of the corresponding projected pseudoinverse row multiplies a separately established l2 bound on error e, including model mismatch. The angular bound follows v0.88, using the estimated amplitude as disk center. No bound asserted without a supplied error bound; no phase guarantee if the disk includes zero. Residual magnitude alone cannot establish error bound because model-aligned error can be invisible. No ID mapping or detector threshold implemented. Batch offline computation; not yet a causal firmware implementation.

## Manufactured exact linear problem
161 evenly spaced points over [-4,4], equal Gaussian templates with normalized l2 norm, amplitudes 1+0.5j and -0.3+0.8j, plus constant and linear complex ground. All four known spacings recover both amplitudes to <1e-10 absolute error in noiseless arithmetic; ignoring the ground yields large errors in this particular fixture. Exact recovery is expected under the assumed model, not a performance improvement claim. A hypothetical independently bounded l2 error of 0.1 gives:

| spacing / sigma | amplitude error gain | phase bound A | phase bound B |
|---:|---:|---:|---:|
| 0.25 | 6.248 | 33.97 deg | 46.99 deg |
| 0.5 | 3.223 | 16.76 deg | 22.16 deg |
| 1 | 1.824 | 9.39 deg | 12.32 deg |
| 2 | 1.444 | 7.42 deg | 9.73 deg |

This shows an additional cost of eliminating unknown ground versus v0.88 ideal no-ground model; no inference about cm, Target ID units, real noise, or achievable depth. Exact template positions, shapes, sample rate, calibration and physical error bounds remain unknown. If only audio/ID is available, the passive benchmark remains the appropriate route. Do not tune this on more manufactured data before calibrated traces or a new falsifiable hypothesis.

## Reproduce
`python iq_template_fit.py` reproduces `iq_template_v089.json` (NumPy). `python -m unittest -q test_iq_template_fit test_phase_separation_limits` passed 17/17 (9 new, 8 related). No Windows or embedded tests. No real measurement or DSP recovery. First connection unchanged. No deployment candidate.
