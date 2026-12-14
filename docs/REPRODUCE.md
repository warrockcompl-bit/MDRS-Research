# Reproduce the MDRS research toolkit

## Supported baseline

The selected new checks ran on Linux x86-64 using Python 3.13.5 and GCC 14.2.0. The dependency versions in `requirements.txt` match the tested environment. Windows/macOS instructions are provided for convenience; they were not executed here. No cloud service or GPU is required. Install dependencies once, then run offline.

```bash
python -m venv .venv
# Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python tools/run_tests.py smoke
python tools/run_tests.py native
python tools/run_tests.py geometry
python tools/run_tests.py extended
python tools/run_tests.py chronology
```

On Windows, install an appropriate GCC-compatible C99 compiler only if running native tests. Set `CC` and `XR_CC` to its executable as needed; Windows native portability is not qualified by the current Linux run.

`python tools/run_tests.py full` runs pytest discovery in `lab/`, not the separate `geometry` and `chronology` research directories. Run those two named suites separately if you need all published test locations. It can take significantly longer. Some research scripts require authorized external datasets or locally regenerated intermediate results. An external-data-dependent result must be explicitly classified as such; absence of private data is not a successful hardware test. The complete curated suite was not qualified in this publication iteration. The exact successful selected test list is maintained in `tools/run_tests.py`.

## Explore modules

The `lab/` layout intentionally keeps original research module filenames and neighboring fixtures. Several original tests use `Path(__file__)` and import other research modules; preserving the common layout avoids breaking reproducibility. Use the topical guides to find relevant modules rather than moving them arbitrarily.

```bash
python lab/analyze.py --help
python lab/package_inventory.py --help
python lab/bench_analysis.py --help
python lab/field_recorder.py --help
python lab/ground_tracking_model.py
```

The [complete tool catalog](TOOL_CATALOG.md) lists the available Python and C99 modules. Exact-build legacy analyses can additionally require GNU binutils (`objdump`), libarchive, or a separately obtained matching local input. The verified selected suites are not proof that every historical CLI can run without those inputs. Each original CLI accepts its documented local inputs. Do not run tools on untrusted archives outside a controlled environment. Use the [data source register](DATA_SOURCES.md) for analyses requiring measured data. Examples and regression tests must be reported separately from device verification.

## Worked examples

Start in the root of the extracted or cloned repository. Neither example requires a detector, third-party data, or network access.

### 1. Synthetic I/Q ground-tracking model

```bash
python lab/ground_tracking_model.py
```

The output is JSON with `synthetic: true` and nine scenarios combining three baseline time constants and three target dwell times. Compare target retention with ground-ramp residuals. The units are normalized; do not infer real detection depth or target ID from this example. The command performs the experiment directly; it does not implement a `--help` interface.

### 2. Generate a reproducible paired field-test schedule

```bash
python lab/field_schedule.py lab/field_plan_quick_v205.json --sha256 600751ebedc7b5a69cca7de1884b7800f1870a9f0782372d8a5145ae6dc440a6 --seed 20261214 -o demo-schedule.csv
```

The bundled plan's SHA-256 is pinned in the command. The fixed seed is for demonstration; record a suitably chosen seed before collecting actual independent measurements. This produces 24 scheduled rows (12 pairs), with fields for scenario, trial ID, configuration, truth and response. Use a new output filename for each run. The CSV is a **schedule**, not a measurement result. For blinded operator recording use the field recorder described in [measurements](MEASUREMENTS.md).

Both commands were executed successfully in the [post-publication audit](PUBLICATION_AUDIT.md).
