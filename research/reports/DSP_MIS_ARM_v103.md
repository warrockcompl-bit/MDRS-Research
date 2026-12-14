> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.103 — freestanding ARM compile and row-rate sensitivity

Purpose: prepare the frozen v0.92/v0.93 detector for a possible embedded target without changing its operating point. Actual X-Terra Pro DSP access remains BLOCKED. No device I/O, modified manufacturer image or vendor updater execution. PROJECT_RULES unchanged.

## Implementation
`MIS_EMBEDDED` is opt-in; default C99 path retains prior logic. The optional GCC/Clang variant eliminates libc calls, uses finite checks with float limits, initializes state explicitly, and processes contiguous spans of the existing symmetric FIR ring before wrapping. Accumulation order and all coefficients are preserved. No fast-math, finite-math-only or FMA contraction; test settings use `-ffp-contract=off`. State remains 792 bytes on host (expected same layout for 32-bit ARM, not measured on device), 684 bytes coefficient ROM, 171 FIR MACs per full sample. No additional RAM buffer. No claim of reduced physical latency. GCC 14.2 paired host benchmark 250,000 samples, 8 runs each, median 36.62 ms baseline versus 36.30 ms candidate, includes Python array conversion/allocation; negligible difference, not evidence of MCU acceleration.

## Cross compilation
Clang 17, ELF32 ARM relocatable objects, hard-float ABI, FPv4/FPv5 single precision, Cortex-M4/M7; `-ffreestanding -fno-builtin -ffp-contract=off -DMIS_EMBEDDED -O2` or `-Os`. All four objects have no named undefined symbols and contain hardware FP instructions. No final link, startup, FPU enable, interrupt, execution or measured cycle count. No firmware binary included.

| Variant | text B | coefficients B | unwind B | stack frames push / FIR / block B |
|---|---:|---:|---:|---:|
| M7 O2 | 1606 | 684 | 40 | 72 / 56 / 48 |
| M7 Os | 874 | 684 | 40 | 32 / 36 / 48 |
| M4 O2 | 1694 | 684 | 40 | 80 / 56 / 48 |
| M4 Os | 896 | 684 | 40 | 40 / 36 / 48 |

For M7 Os, text+rodata 1558 B, plus unwind 40 B; reported frame sum block→push→FIR 116 B (excluding caller/interrupt, linker layout). O2 corresponding 176 B. Actual runtime depends on memory placement/cache/wait states, FPU mode, sample rate and competing tasks. ST confirms the H723 candidate has Cortex-M7, FPU; this does not identify the Pro MCU. https://www.st.com/en/microcontrollers-microprocessors/stm32h723-733.html ; https://www.arm.com/products/silicon-ip-cpu/cortex-m/cortex-m7 . New search did not provide verified Pro MCU or inner firmware format. Prior evidence boundaries unchanged.

## Full host parity and tests
Exact original MIS2019 digest checked, 1669 sweeps / 1,980,347 samples; paired GCC baseline and embedded output score bit patterns and alarms identical, max score error zero. Minimum sample distance to threshold 3.9488e-7, so alternate floating-point modes still require verification. 12 embedded-contract cases including all ring positions, invalid-output preservation and subnormals, plus 27 prior tests in GCC (39 total); Clang 21 affected stream tests PASS. Tests are host, not ARM execution. Cross-compile diagnostic initially required specifying `--mcpu` for objdump to decode FP instructions; corrected. JSON retains raw stack frames, section sizes and host timing.

## Row subsampling stress (new, no retuning)
1089 original v0.92 sweeps, frozen axis/threshold. Keep every d-th row for d=1,2,4 and evaluate every possible offset. Not a controlled physical resampling or sample-rate experiment (no antialias, timebase unknown, different effective windows/startup). All 225 coin and 218 other-metal sweeps alarm for every offset. Empty-ground alarms: original 6/174; d=2 first offset 11/174, 2/174 for all offsets, 21/174 for any offset; d=4 first offset 4/174, 0/174 for all, 11/174 for any. At d=4, 101 of 4356 subsampled sweeps are shorter than 193 rows. These are ranges across offsets per sweep, not simultaneous detector error rates; do not infer improvement by discarding data. Need native I/Q rate and bandwidth before selecting FIR lengths. No classifier or calibration promotion; difficult soil gate remains failed.

## Reproduce
`python mis_arm_audit.py /path/MIS2019.zip --output fresh_arm.json` (clang ARM backend, GNU readelf, llvm-objdump, host cc, h5py, NumPy); `python mis_rate_audit.py /path/MIS2019.zip --output fresh_rate.json`; `python -m unittest -q test_mis_arm test_mis_stream test_mis_sample_benchmark test_mis_coin_benchmark`; `CC=clang python -m unittest -q test_mis_arm test_mis_stream`. Outputs use exclusive creation. No raw data copied to package. No remaining useful repeat firmware scans without new evidence. Next: physical factory inventory and measured sample/timebase/signal-path access, or independent new acquisition. No request for extra tools.
