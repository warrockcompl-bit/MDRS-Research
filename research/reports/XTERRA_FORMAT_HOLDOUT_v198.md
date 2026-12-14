> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.198 — falsification of the v197 envelope heuristic

## Scope and input provenance
Parent v0.197 SHA-256 `804d77eef48970a3df7fbee416f79db54508a324b9414549c6d8b1a9430eb6fb`; parent ZIP CRC PASS; project rules unchanged. The feature data from v197 were used rather than repeating the USB capture extraction; the exact input report SHA-256 is recorded. No target firmware decoding or device access was performed.

The planned comparable MCU corpus could not be acquired here. The official MicroPython STM32H7 download directory (https://micropython.org/download/?mcu=stm32h7) and NUCLEO_H743ZI2 release page (https://micropython.org/download/NUCLEO_H743ZI2/) document actual STM32 firmware. The pinned v1.27.0 Intel HEX URL https://micropython.org/resources/firmware/NUCLEO_H743ZI2-20251209-v1.27.0.hex could not be fetched via web, direct curl (DNS failure) or container download. No source bytes or hashes are claimed. These releases would supply known executable inputs, not evidence that Minelab uses the same format or a known encrypted firmware corpus.

Instead, execute two independent-of-target validation procedures on host control samples: (1) grouped leave-one-source-out over the 8 original sources, excluding all 7 transforms of a source simultaneously from reference envelopes; (2) compare 28 new controls from 4 additional x86-64 ELF sources (pandoc, libz3, libdnnl, libinkscape) against the original unmodified envelopes. The new source prefix hashes are distinct from training inputs. All use the original 787456-byte interior samples and control transforms; software-family independence is not established by hashes. Actual feature vectors, candidates, outcomes, dependency versions and provenance are persisted. The results are descriptive only. No training was performed using target features, and no threshold was selected on target outcomes. A candidate is a family with no more than the given number of feature-envelope misses. No candidates or multiple candidates are abstentions; even single-candidate cases can be wrong.

## Results
| Maximum feature misses | Original grouped: unique correct / wrong / abstained | New host controls: unique correct / wrong / abstained |
|---|---:|---:|
| 0 | 14 / 4 / 38 | 2 / 1 / 25 |
| 1 | 24 / 4 / 28 | 6 / 4 / 18 |
| 2 | 28 / 4 / 24 | 6 / 3 / 19 |
| 3 | 18 / 2 / 36 | 6 / 1 / 21 |

Abstained combines no candidate and multiple candidates, including candidate sets excluding the known label. At threshold zero, 1/8 original XZ controls and 0/4 additional XZ controls are uniquely identified correctly. Two known AES-CTR controls, one from the grouped corpus (libLLVM) and one from the new holdout corpus (libdnnl), are uniquely mislabeled XZ. The two Minelab targets uniquely match XZ at threshold zero but become ambiguous at threshold one. Thus the apparent XZ resemblance is specifically falsified as a reliable discrimination rule by counterexamples of known AES controls. It does NOT falsify the physical possibility of XZ in a proprietary container, nor does it establish AES. Do not retry speculative raw LZMA decoding solely from v197 similarities. Neither algorithm nor key is identified; the target conclusion is ABSTAIN.

## Reproduction
`python -B xterra_format_holdout.py -o grouped-only.json` evaluates the recorded v197 feature data using the standard library. For additional local executable sources: `python -B xterra_format_holdout.py --holdout PATH1 --holdout PATH2 --holdout PATH3 --holdout PATH4 -o report.json` (optional v197 lab dependencies). Do not use compressed or padded short source files as substitutes for MCU firmware. Exact source prefixes and vectors are in `xterra_format_holdout_v198.json`. The nine new tests cover alignment, duplicate and invalid input rejection, grouped split, documented outcomes and regeneration from stored external vectors. Targeted regression: 80 tests PASS (nine new). Device I/O, full unrelated regression and exact upstream pin verification NOT_RUN. No raw private USB captures or target bodies are added.

## Next
MCU reference acquisition remains BLOCKED in this runtime. An independently obtained, documented corpus from multiple MCU codebases, with documented transforms and source-held-out validation, is necessary before investing further in this statistical approach. Prioritize a device-side format/bootloader evidence path independent of statistical similarity. If no independently discriminating evidence is available, retain the blocker rather than repeatedly running the same classifiers. No user action is necessary for this checkpoint; firmware recovery and improved physical detection are unverified.
