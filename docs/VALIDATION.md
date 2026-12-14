# Publication validation — public research edition 0.1.0

Date: 14 December 2026. Source archive verified against its pinned SHA-256 manifest for the selected freeze ZIP payloads; the internal v0.225 checkpoint matched its recorded SHA-256. No private-input ZIP was downloaded for publication.

| Check | Result | Scope |
|---|---|---|
| Selected smoke suite | **PASS — 243 tests** | Offline parsers, ground/phase/IQ, field recorder, historical derived-statistics tests |
| Selected native suite | **PASS — 60 tests + 200 subtests** | C99 reference streams, PCM ingress, I/Q, QR and weighted stream |
| Standalone record geometry | **PASS — 5 tests** | seq407 mathematical model tests |
| Extended offline suite | **PASS — 391 tests + 61 subtests** | 43 additional original test modules; local synthetic and aggregate report controls |
| Standalone radio chronology | **PASS — 9 tests + 2 subtests** | seq405 synthetic controls, no raw capture |
| Complete selected historical suite | **PARTIAL / NOT QUALIFIED** | Initial run found missing fixtures; the identified packaging dependencies were supplied. Further comprehensive runs did not complete within the execution budget. No claim of full regression PASS. |
| Physical detector / firmware flashing | **NOT_RUN** | No device interaction |
| Windows and macOS | **NOT_RUN** | Only Linux verified in this publication preparation |
| Source confidentiality screening | **PASS for defined automated checks** | Explicit allowlist, no raw binaries/private ZIPs, known private URL, personal path, email, credential-pattern scan; not an exhaustive security or legal certification |

Environment: Python 3.13.5, Linux x86-64, GCC 14.2.0; numpy 2.3.5, scipy 1.17.0, h5py 3.15.1, openpyxl 3.1.5, lz4 4.4.5, pytest 9.0.2. Run the exact five successful suites using `python tools/run_tests.py smoke`, `native`, `geometry`, `extended`, and `chronology`. Original three unchanged suites retain their prior evidence; the extended and chronology suites were run separately during the expansion. All selected suites together represent 708 test cases and 263 additional subtests. The additional dependency versions are cryptography 46.0.4, brotli 1.2.0.

Results do not establish device compatibility, decoded proprietary firmware, or performance improvement. Historical research PASS values are retained in the historical reports, not added to the new test count. The public repository must be independently read back after publication.

## Post-publication verification

The original release qualification above is retained unchanged. The [14 December 2026 post-publication audit](PUBLICATION_AUDIT.md) records the verified public release commit/tree, additional independently completed test modules, worked examples and remaining limitations. The tag `v0.1.0` continues to refer to the original 545-file snapshot.
