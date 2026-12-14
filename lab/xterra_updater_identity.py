#!/usr/bin/env python3
"""Compare local X-Terra Pro installer files with the analyzed releases."""

import argparse
import hashlib
import json
import os
from pathlib import Path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("installers", nargs="+", type=Path)
    args = parser.parse_args(argv)
    reference = Path(__file__).with_name("xterra_reference_hashes_v051.json")
    try:
        windows = json.loads(reference.read_text(encoding="utf-8"))
        known = {
            windows["exe_sha256"]: "windows_v051",
            # Full DMG SHA-256 from XTERRA_MAC_ANALYSIS_v071.md.
            "06ec13d6cc0f23758feb76704bd8a069c40d923bea41fd8e3a82497c0031698a": "macos_v071",
        }
        files = []
        for path in args.installers:
            with path.open("rb") as stream:
                before = os.fstat(stream.fileno())
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
                after = os.fstat(stream.fileno())
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                parser.error(f"File changed while being read: {path.name}")
            files.append({
                "file": path.name,
                "size": before.st_size,
                "sha256": digest,
                "reference": known.get(digest),
                "result": "MATCH" if digest in known else "UNCLASSIFIED",
            })
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    print(json.dumps({"files": files}, indent=2))
    return int(any(item["result"] == "UNCLASSIFIED" for item in files))


if __name__ == "__main__":
    raise SystemExit(main())
