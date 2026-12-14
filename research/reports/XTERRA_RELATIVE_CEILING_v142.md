> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.142 — propagate reference power uncertainty into residual gates
Base v0.141 ZIP CRC PASS. PROJECT_RULES.md retained; GLOBAL_PROJECT_STANDARD.md absent. No firmware or physical device access.

## Change
The default streaming normal-equation core used its reference power uncertainty estimate for the amplitude floor but not the relative residual ceilings. If fitted reference power is p and its engineering uncertainty margin is g, a ceiling p*l² inherits uncertainty g*l² (assuming fixed l). Add that term and 4*DBL_EPSILON*limit for ceiling arithmetic to the existing residual margin, for both reference and signal channels. Constant centered PCM input retains its exact zero residual fast path. The optional buffered and QR evaluators already propagate reference-power uncertainty and remain unchanged. No per-frame operations, state, calibration or FIR changes. The combined margin remains an engineering estimate, not a certified bound on floating-point error. Potential trade-off: additional conservative rejection near a ceiling, especially for ill-conditioned bases.

## Evidence and qualification
For synthetic fs=192000, f=95999, n=400, target 5000 Hz cosine amplitude .05, reference cosine amplitude .3 with DC .6 and phase .7, set signal ceiling to nominal SVD relative residual times (1+1e-8). v0.141 accepted; v0.142 returns XR_INVALID/XR_RESOLUTION. Nominal SVD actually allows this case; it is an inconsistency with the engineering margin, not a demonstrated false acceptance against the nominal oracle. Search of additional tight nominal boundaries did not reproduce a clear actual false accept. The 3 new tests and 32 subtests cover the reproducer, both relative gates at four profiles (including near Nyquist), unambiguous thresholds and recovery on constant signal.

Run: OPENBLAS_NUM_THREADS=1 python -m pytest -q test_xterra_ceiling_v142.py test_xterra_floor_v141.py test_xterra_ref_stream.py test_xterra_residual_v130.py test_xterra_ref_pipeline.py test_xterra_pcm_ingress.py test_xterra_runtime_v129.py test_xterra_buffered_v134.py test_xterra_qr_v135.py. GCC 50 tests +474 subtests PASS; same with XR_CC=clang CC=clang. Four exact baseline/candidate nominal differential runs (GCC/Clang, O2, MIS_EMBEDDED, ffp-contract=off) each 17,472,000 frames, 18,648 blocks, same named-field hash 73fc5996377ee6b9. ARM default 5528 bytes (+16 vs 5512), default and buffered/weighted QR relocatable links PASS, no undefined symbols. No new benchmark of execution time. See JSON.

## Source review (2026-11-30)
https://usa.minelab.com/x-terra-pro-software-upgrade remains the official stock utility route, not independently verified recovery. https://zenodo.org/records/21314127 provides geophysical drone VLF-EM in-phase/quadrature survey data, but not native synchronous coil ADC or controlled small-target measurements; not acquired or promoted. https://b2find.eudat.eu/dataset/35b6de97-570d-5725-b66f-e8a64f12fcff describes CMD Mini Explorer field survey with 71 cm coil spacing, not an X-Terra validation corpus. No new compatible dataset found in bounded search. No repeat of completed MIS/FerroDSP experiments or factory-package scans.

## Next gate
Do not tune conservative margins on the same synthetic set. Seek new native evidence or concrete correctness defects. Firmware, ADC roles, recovery and physical improvement remain BLOCKED; no user action before delivery.
