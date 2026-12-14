> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.133 — paired PCM24 decode
Base v0.132 ZIP CRC PASS. PROJECT_RULES unchanged. GLOBAL_PROJECT_STANDARD.md absent. Offline experimental code, not Minelab firmware.

## Changes and rejected alternative
- `xi_push` validates layout once, validates both padding fields in the appropriate representation and converts both 24-bit values using a defined signed arithmetic mapping `(int32_t)(u ^ 0x800000u) - 8388608`. Both operands of the subtraction fit signed 32-bit and the result is in the PCM24 range. Existing public `xi_decode` remains unchanged as an independent reference. Malformed words may be decoded internally but never enter moments because `ok` is false; stale frames still cannot mutate state. Rail checks, result flags, sequence and reset semantics unchanged. No ABI/state size, FIR, calibration, oscillator or demodulator changes.
- Tested a separate integer centering variant (int32 origin, convert differences to binary64). Exact differential output, ARM 5322 B, but host throughput ratios GCC 0.89783 and Clang 0.84872; rejected and reverted all changes. Raw benchmark retained, not shipped as a runtime option.

## Tests
`OPENBLAS_NUM_THREADS=1 python -m pytest -q test_xterra_pcm_ingress.py test_xterra_ref_pipeline.py test_xterra_runtime_v129.py test_audit_v118.py test_mis_arm.py` — 38 passed, 2 subtests passed (GCC); repeat `XR_CC=clang CC=clang` — same. Two new tests cover 12,288 padding cases (3 layouts x 2 target slots x 4 values x 256 bytes x 2 physical slots), and 24 rail/stale/recovery cases. Existing single-word exhaustive check (50,331,648 conversions), 220-block replay all layouts and slot orders, output ownership, malformed input and resets PASS. No unrelated measured replay repeated; DSP unchanged.

`python verify_arm_pipeline.py` PASS: 5408 B text/rodata versus 5330 B (+78 B), 0 B data/bss, no unresolved symbols. Relocatable Cortex-M7 only, not executable firmware.

## Host performance
ABBA comparison via existing `xterra_basis_audit_v131.py` with new optional `--layout` argument, `--runs 3` per configuration. Timing driver now encodes all three layouts, default remains HIGH24. All non-timing rows equal. Each final layout/CC variant: 80,640,000 timed frames; six pairs total 967,680,000 timed frames. Differential driver independently covers all 72 configurations and 17,472,000 frames per variant/compiler per layout comparison; final three comparisons total 209,664,000 frames, identical named-field hash `73fc5996377ee6b9`. Preliminary high24 pair and rejected centering benchmarks are additional, not included in final totals. Raw rows in `xterra_pair_decode_v133.json`.

| Layout | GCC throughput ratio | Clang throughput ratio |
|---|---:|---:|
| HIGH24_ZERO | 1.17969 | 1.21818 |
| LOW24_ZERO | 1.23139 | 1.15641 |
| LOW24_SIGN | 1.20361 | 1.13057 |

Reproduce: `python -B xterra_basis_audit_v131.py /path/to/MDRS-v0.132 --runs 3 --layout 1 --output fresh.json` (repeat 2/3, new output paths). Initial multi-layout invocation timed out during third layout; reran that layout separately. CPU scheduling/frequency uncontrolled, only host synthetic timing, and no hardware timing claim. Duplicated layout logic is deliberately checked against public decoder; no weakening of malformed frame rejection. Accept +78 B code for measured throughput improvement. No new detection improvement demonstrated.

## Public research delta (2026-11-30)
- Official stock release unchanged on https://usa.minelab.com/x-terra-pro-software-upgrade and https://www.minelab.com/security-vulnerability (1.79.0-3.3.4).
- https://github.com/wadejerl/metal_mapper describes eight-channel Clone-PI derivative with STM32G474 and position-tagged survey samples. Different pulsed technology; no paired X-Terra VLF PCM24 corpus or exact-device recovery evidence. https://www2.bgs.ac.uk/nationalgeosciencedatacentre/citedData/catalogue/aaf20915-1c3e-40f3-bc00-dafe593ff9e5.html contains geophysical induction-coil data, not synchronized labelled detector target/reference capture. No independent suitable corpus acquired; no stock package reanalysis.

## Next gate
Continue only concrete offline defects or evidence-supported resource improvements. Native capture, channel roles, factory executable, verified recovery, physical sensitivity/separation/ID and MCU timing remain BLOCKED. Passive first connection unchanged; no user action required now.
