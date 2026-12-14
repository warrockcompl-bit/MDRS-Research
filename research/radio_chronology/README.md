# X-Terra Pro update chronology (seq405)

Independent, offline aggregate analysis of two previously captured factory update sessions. The source and synthetic tests are provided; original PCAPNG files are not. Exact-capture inputs are SHA-256 pinned. The historical aggregates are observations, not a hardware test in this release. They do not establish the causes of retries, internal Control Pod decoding, installed Flash equality or detection performance.

```bash
python tools/run_tests.py chronology
```

Run that command from the repository root. The nine synthetic tests and two additional subtests validate aggregation and boundary/error handling without device access or capture files. [Historical result](results.json) and [original script](radio_chronology.py).
