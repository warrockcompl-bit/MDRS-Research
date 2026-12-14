> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.190 — checkpoint verification and remaining evidence

Base: complete v0.189. Exact parent SHA-256, CRC and project-rules SHA-256 verified. No product code or firmware changes. The full available Python regression was run as a separate verification step because recent checkpoints used scoped tests only. The first run was interrupted by a 24-second process limit (no failures shown); the second completed independently.

Command: `python -B -m pytest -q --disable-warnings -o cache_dir=/tmp/mdrs190-pytest-cache` in the extracted v0.189 directory. Linux, Python 3.13.5, pytest 9.0.2. Installed audit dependencies match `requirements-audit.txt`: numpy 2.3.5, scipy 1.17.0, h5py 3.15.1, openpyxl 3.1.5, lz4 4.4.5. Result: 1206 passed, 13 skipped, 633 subtests passed in 36.23 s. Full log: `regression_v190.log`. The exact skip reasons were not captured in this run; skipped tests are not credited as PASS. The Windows scripts, live hardware, flash and physical detection were not independently exercised. All 638 original archive files remained byte-identical after the run. Generated Python caches are excluded.

Shared standard: attempted the exact `warrockcompl-bit/Project-Standards` ref `f340912515c3ebd759c4fce27dbc588a2468ecb8` using the GitHub connector, which returned 404 (No commit found for the ref). Default-branch file was accessible, with header v1.11.7 and inconsistent older footer. This is not a match for the adopted v1.11.9, so no standard change is made. Local PROJECT_RULES.md verified.

## Next action: actual evidence, not another software-only iteration

No new distinct Control Pod image, format specification, PCB mapping or raw signal acquisition was provided. Detection-code recovery remains BLOCKED; measured performance and Flash operations remain NOT_RUN. The evidence and tooling already in v0.189 suffice to start a real factory settings pilot. Do not repeat installer scans or create another synthetic benchmark without a new source or concrete defect.

Two independent routes are available:
- Firmware: obtain a reply to the already prepared service inquiry in `XTERRA_PHYSICAL_EVIDENCE_v189.md` (not sent). A service identity mapping alone does not establish access to executable code; ask for format/acquisition documentation for the exact revision.
- Performance: on Windows, extract the package, run `START_XTERRA_PILOT.cmd`, use recovery speed 1 versus 3 as the initial example (same remaining settings), and record actual results with a coin, iron nail and empty control area. Follow `BENCH_PROTOCOL.md`. One may stop after complete pairs and resume. Default plan is 60 pairs, 120 observations; partial pilot cannot qualify an improvement. Send the resulting `pilot-export-*` directory as ZIP or provide `pilot-v187.sqlite3`. No new purchase or USB link needed. Do not claim that a factory-settings result is a firmware modification.

The next implementation stage is evidence-driven; the present checkpoint is a verification-only delta and contains no new detection algorithm. No simulated data are offered as physical evidence.
