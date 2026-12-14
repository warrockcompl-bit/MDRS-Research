> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.215 — independent Minelab subspace-method applicability

Parent v0.214: archive digest and all 703 member CRCs verified. PROJECT_RULES.md retained. Objective remains recovery and modification of the exact owner's X-Terra Pro firmware; this research is not a substitute for that objective.

## New independent source
Minelab Electronics Pty Ltd application US20260050103A1, published 2026-02-19, priority 2024-08-19, inventor Philip Shane Wahrlich: https://patents.google.com/patent/US20260050103A1/en . The publication describes target separation and soil estimation using a low-rank signal subspace derived from I/Q observations, then normalized projection residuals against spectral candidates. The worked example has three frequencies (6250, 18750, 43750 Hz), not an established configuration of X-Terra Pro. Claim 15 explicitly specifies 2 real dimensions per frequency in a multifrequency embodiment. It is an application, not evidence that the owner's hardware or firmware implements this method. No firmware container or executable is disclosed. Publication identifier was not found in the prior archive's .md, .json, .py, .c or .h contents. Related results WO2025264537A1, WO2025264558A1 and WO2025264551A1, published 2025-12-26, describe reconfiguration but are assigned to Garrett Electronics, not Minelab; not applicable evidence for the target device.

## Independent applicability calculation
With one simultaneous I/Q pair per time sample, a two-dimensional observation space is available. If two independent spectral responses and independently varying amplitudes span that space, retaining rank 2 produces the identity projector; normalized residuals are zero for every nonzero candidate. Retaining rank 1 avoids a full projector but does not generally preserve both responses. This is a limitation of the specific projection method with those inputs, not an impossibility theorem for all single-frequency separation methods. Multiple independent receivers, other measurements, waveform information or prior constraints could change the problem; none is established here. Compare v0.151 (phase diversity and identifiability) and v0.98 (external multifrequency measurements); do not infer native Multi-IQ or compatibility.

The following deterministic synthetic experiment uses ideal conducting-loop models, two partially overlapping Gaussian amplitude profiles with a 10:1 peak ratio, no noise and 128 samples. The single 10 kHz frequency and Gaussian envelopes are experimental choices; the three-frequency set and two model characteristic frequencies are from the publication. The normalized squared residual for candidate s is ||s-U_r U_r^T s||²/||s||². Lower is closer, not probability. No detection threshold chosen.

| Characteristic frequency (Hz) | One frequency, rank 2 | Three frequencies, rank 2 |
|---:|---:|---:|
| 1000 | 1.24e-31 | 0.20426709 |
| 10000 (included) | 1.97e-31 | 9.67e-31 |
| 30000 | 1.93e-31 | 0.03314162 |
| 100000 (included) | 1.08e-31 | 5.26e-31 |
| 1000000 | 5.19e-32 | 0.04264371 |

Both matrices have numerical rank 2. In the single-frequency rank-1 case a 30 kHz candidate absent from the model had residual 0.00299647, below both included candidates (0.15807153 and 0.07470726). Thus choosing rank 1 alone does not solve the ambiguity. In the three-frequency example, the tested three absent candidates have positive residuals, but this is not a general uniqueness or measured performance guarantee. If amplitudes are proportional, rank collapses even with three frequencies. Noise, mineralization and calibration are not represented. No exact X-Terra Pro data.

## Reproduction (existing NumPy, standalone snippet)
```python
import numpy as np
for freqs in ([10000.], [6250., 18750., 43750.]):
    f = np.array(freqs)
    t = np.arange(128)
    a = np.exp(-((t-45)/17)**2)
    b = 10*np.exp(-((t-55)/17)**2)
    def s(fc):
        x = f/fc
        return np.stack((x*x/(1+x*x), x/(1+x*x)), axis=1).ravel()
    X = np.stack([s(10000), s(100000)], axis=1) @ np.stack([a,b])
    u, _, _ = np.linalg.svd(X, full_matrices=False)
    assert np.linalg.matrix_rank(X) == 2
    for rank in (1, 2):
        U = u[:,:rank]
        scores = [np.linalg.norm(s(k)-U@(U.T@s(k)))**2/np.linalg.norm(s(k))**2
                  for k in (1000,10000,30000,100000,1000000)]
        print(freqs, rank, scores)
        if rank == 2:
            if len(freqs)==1:
                assert max(scores) < 1e-20
            else:
                assert max(scores[1],scores[3]) < 1e-20
                assert min(scores[0],scores[2],scores[4]) > 0.03
```

## Decision
Do not implement another production DSP module based solely on this paper or claim this is a route to modified firmware. No new firmware format evidence. No hardware I/O, write, purchase, or software regression. The numeric reproduction executed successfully in the current environment. Restore the README entry for v0.214 (previous leading heading was v0.213) and link this report. Exact pinned global standard not reverified. Reopen firmware analysis on independently verified exact-model material; existing USB/firmware scans remain closed without new input.
