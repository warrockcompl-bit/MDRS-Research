# Evidence matrix — X-Terra Pro firmware recovery and detection DSP

Research cutoff: **13 December 2026, seq413**. Status: FROZEN_PENDING_NEW_EVIDENCE / BLOCKED_NO_DECODED_FIRMWARE. This is a retrospective summary of recorded research, not a fresh reproduction of unavailable private inputs.

| ID | Finding | Evidence scope | Limitation |
|---|---|---|---|
| MDRS-FW-001 | Host-side MLBv3 packaging and transfer boundaries were characterized; package and transported bodies can be distinguished. | Exact historical host inputs and capture analyses; structure, hashes, CRC | Not evidence of decoded Control Pod code. |
| MDRS-FW-002 | Control Pod bodies for the two Pro targets differ; investigated radio component bodies matched within the Pro pair. | Historical exact-pair byte comparisons | Does not locate DSP or establish inner image format. |
| MDRS-FW-003 | In tested clear standard-format marker scan, no supported marker matched any offset in four reference-matched bodies. | [v0.199](reports/XTERRA_STANDARD_CONTAINER_v199.md), negative result | Does not rule out transformed/compressed/custom encodings. |
| MDRS-FW-004 | Historical CTX 3030 receiver code was found and executed on a matching CTX input; exact full-input checks rejected both tested Pro bodies. | seq413, CTX comparison | Not a Pro receiver. No vendor binaries or disassembly are distributed. |
| MDRS-FW-005 | Six paired EQUINOX 600/800 MBU bodies matched after outer-layer processing across the tested 2.0 and 3.0 distributions. | seq411: six pairs, 5,511,168 compared body positions, zero byte differences | Equality of transported bodies does not establish receiver-side decoding or firmware compatibility. |
| MDRS-FW-006 | Host-side X-TERRA-UM version mapping and temporary file naming were distinguished from receiver identity. | seq412 static host analysis | No processor identity, output memory mapping, or inner transformation established. |
| MDRS-FW-007 | Record-length geometry alone could not uniquely establish a radio record format. | seq407; [original analysis and tests](record_geometry/) | Models are bounded conditional hypotheses, not a decoded protocol. |
| MDRS-HW-001 | One external board-image study supports candidate STM32H725 and PCM186x investigation. | [v0.114](reports/XTERRA_HARDWARE_ADC_v114.md), manufacturer component documentation | No model-wide BOM, no proof of the actual board revision or running configuration. |
| MDRS-USB-001 | The tested unit switched to PC mode when connected by USB; normal detection resumed after disconnection. | Prior owner observation | No simultaneous acquisition of native detector I/Q over USB demonstrated. |
| MDRS-DSP-001 | Independent measured MIS benchmarks and synthetic experiments quantify phase, false-alarm and separation tradeoffs. | [Measured MIS](reports/DSP_MIS_MEASURED_v091.md), [MPT](reports/DSP_MPT_MEASURED_v090.md) | Different apparatus; not evidence of Pro factory detection gains. |
| MDRS-DSP-002 | Independent C99 streaming and reference implementations can be tested without hardware. | [C99 streaming](reports/DSP_MIS_C_STREAM_v093.md), [ADC ingress](reports/XTERRA_PCM_INGRESS_v117.md) | Not a firmware image and not a proven real-time detector implementation. |
| MDRS-FIELD-001 | Controlled paired experiments and statistical gates were prepared and tested with synthetic observations. | [v0.225](reports/XTERRA_SESSION_COMPARISON_v225.md) and [protocol](reports/BENCH_PROTOCOL.md) | No physical improvement qualified. |

## seq405–413: why the project is paused

- seq405: aggregation of two private update captures reproduced transfer chronology; no decoder obtained.
- seq406: exact-build MUU host GET/ERR analysis established a narrower interpretation of observed exchange records. Receiver transformation remained unknown.
- seq407: conditional record geometry did not identify a unique format. Its original standalone analysis code is included.
- seq410: comparison of publicly distributed installers and their resources did not yield an independent exact-model Control Pod executable.
- seq411: cross-distribution EQUINOX MBU equality was established for six paired bodies.
- seq412: host-side version mapping and `cp.mbu` naming were qualified, without establishing receiver internals.
- seq413: CTX 3030 provided a real historical receiver example, but tested Pro bodies failed the full-input format check. The project was archived, awaiting a new discriminating source.

The archived raw inputs, static instruction witnesses and private captures are not distributed. The summary distinguishes their historical findings from experiments independently runnable from this package.

## Evidence labels

- **PASS (test):** a stated procedure ran and met its criterion; not a claim about a different model or real hardware.
- **FAIL (hypothesis):** a specifically tested hypothesis was rejected within its stated assumptions.
- **BLOCKED:** needed evidence, input or interface is missing; not proof of impossibility.
- **NOT_RUN:** no test was performed at that scope.

Current exact-model firmware recovery: **BLOCKED**. Modified firmware acceptance, detection improvement, hardware validation and flashing: **NOT_RUN / not established**.
