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

`python tools/run_tests.py full` invokes the complete curated historical Python test set. It can take significantly longer. Some research scripts require authorized external datasets or locally regenerated intermediate results. An external-data-dependent result must be explicitly classified as such; absence of private data is not a successful hardware test. The complete curated suite was not qualified in this publication iteration. The exact successful selected test list is maintained in `tools/run_tests.py`.

## Explore modules

The `lab/` layout intentionally keeps original research module filenames and neighboring fixtures. Several original tests use `Path(__file__)` and import other research modules; preserving the common layout avoids breaking reproducibility. Use the topical guides to find relevant modules rather than moving them arbitrarily.

```bash
python lab/analyze.py --help
python lab/package_inventory.py --help
python lab/bench_analysis.py --help
python lab/field_recorder.py --help
python lab/ground_tracking_model.py --help
```

The [complete tool catalog](TOOL_CATALOG.md) lists the available Python and C99 modules. Exact-build legacy analyses can additionally require GNU binutils (`objdump`), libarchive, or a separately obtained matching local input. The verified selected suites are not proof that every historical CLI can run without those inputs. Each original CLI accepts its documented local inputs. Do not run tools on untrusted archives outside a controlled environment. Use the [data source register](DATA_SOURCES.md) for analyses requiring measured data. Examples and regression tests must be reported separately from device verification.
