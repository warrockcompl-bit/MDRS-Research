> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.188 — differential passive TX evidence

Base v0.187; exact parent SHA-256 and project rules checked. The shared standard file is not bundled and the pinned public raw URL was not accessible during this iteration. No changes to firmware, USB client, C DSP or field recorder. No new firmware image or raw receiver data.

## Why
The existing `bench_analysis.py spectrum` reports peaks relative to the strongest peak in a single recording. That is useful for inventory, but a peak also present when the detector is off can be mistaken for an emission candidate. `tx_baseline.py` uses the existing FFT implementation with absolute PCM amplitude normalization and a matching OFF reference. No new dependencies.

## Procedure
Use an isolated passive pickup loop and fixed geometry, gain, input chain and recorder settings as described in BENCH_PROTOCOL. Record detector OFF and ON separately in the same setup; record profile, frequency, coil, physical settings, and measured sample rate/analog bandwidth. Capture at least four FFT windows (default minimum 32768 samples in each file). Repeat in a second session if a candidate appears; use only safe input levels and do not connect directly to a driven coil. For a known 192 kHz acquisition chain with verified bandwidth:

```
python -B tx_baseline.py detector-on.wav detector-off.wav --n 8192 --windows 4 --high 50000
```

For a 48 kHz chain, use a lower upper bound (e.g. 20000 Hz); it cannot establish whether a signal is absent above Nyquist. A nominal WAV rate alone is not analog-bandwidth evidence. Do not compare unequal gain or geometry; software cannot detect AGC or guarantee matching gain. Input is PCM16 WAV, not USB or raw RX/IQ data.

## Algorithm and interpretation
- Nonoverlapping evenly spaced complete windows; equal FFT size, sample rate and channel layout. Hann window, DC removal and coherent gain normalization. Both source SHA-256 values included. Samples outside selected windows are not evaluated. Exact PCM rail in any selected window makes the entire comparison uninterpretable; analog clipping below rail is not detectable reliably.
- ON median spectrum provides local peak candidates at least 0.001 full-scale bin amplitude and within 35 dB of its strongest in-band bin by default. Candidates separated by more than four FFT bins. Each candidate uses the same +/- two bins in ON and OFF, then compares the smallest ON-window amplitude with largest OFF-window amplitude. Default elevation threshold 12 dB; one PCM count denominator floor. No significance or independence claim; thresholds are configurable screening choices, not validated X-Terra thresholds.
- `ELEVATED_CANDIDATE` means only that a peak met this screening rule. `NOT_ESTABLISHED` does not prove a signal absent. A transient missing from even one selected window does not pass. `frequency_bin_hz` is an FFT bin center, not precision carrier estimation; nearby candidates may merge. Harmonic flags use bin-resolution tolerance and are hypotheses. Artifacts, changed EMI and gain, aliasing and harmonics remain possible. No RX, Multi-IQ, firmware or detection performance claim.
- A useful new physical result would be repeatable differential spectra for each actual factory TX frequency. If none are available, do not further tune hypothetical TX/RX algorithms solely on synthetic data.

## Verification
Targeted regression: `python -B -m pytest -q test_tx_baseline.py test_tx_spectrum.py test_bench_analysis.py test_field_recorder.py test_field_schedule.py` — 41 tests and 5 subtests passed. Ten new tests exercise common interference, identical reference, harmonics, clipping, silence, capture mismatch, Nyquist, minimum floor, intermittent signals, CLI JSON. All recordings are generated in temporary directories, not physical measurements. No full unrelated regression or Windows execution.

## State
Control Pod inner recovery and exact PCB-to-USB revision mapping remain BLOCKED. Physical TX acquisition, raw RX acquisition, Flash read/write and measured detection improvement remain NOT_RUN. New tool enables a controlled independent measurement rather than further analysis of the same official installers; not a mod. User need not buy new equipment. If no compatible pickup measurement is available, the existing field recorder remains the practical zero-cost detector performance path.
