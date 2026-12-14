#!/usr/bin/env python3
"""Matched-length descriptive statistics for verified update bodies.
Lab-only dependencies: numpy, cryptography, brotli, lz4. No device I/O or body export.
The control sources are explicit local executables, not target firmware.
"""
import argparse
import bz2
import hashlib
import importlib.metadata
import platform
import json
import lzma
from pathlib import Path
import zlib
from collections import defaultdict
import numpy as np
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
import brotli
import lz4.frame
from xterra_update_capture import review, digest, LIMIT

N = 787456
WINDOW = 1024
MAX_SOURCE = 8 * 1024 * 1024
FAMILIES = ('aes_ctr', 'shake256', 'deflate', 'xz', 'bzip2', 'brotli', 'lz4')


def features(data):
    if len(data) < WINDOW or len(data) % WINDOW:
        raise ValueError('Need whole nonempty 1024-byte windows')
    a = np.frombuffer(data, dtype=np.uint8)
    n = len(a)
    counts = np.bincount(a, minlength=256).astype(float)
    expected = n / 256
    chis = np.array([np.sum((np.bincount(w, minlength=256)-4)**2/4)
                     for w in a.reshape(-1, WINDOW)])
    pairs = (a[::2] & 240) | (a[1::2] >> 4)
    pc = np.bincount(pairs, minlength=256).astype(float)
    pexp = len(pairs) / 256
    f = a.astype(float)
    return dict(byte_chi2=float(np.sum((counts-expected)**2/expected)),
                window_chi2_mean=float(chis.mean()),
                window_chi2_p95=float(np.quantile(chis, .95)),
                nibble_pair_chi2=float(np.sum((pc-pexp)**2/pexp)),
                adjacent_equal_rate=float(np.mean(a[:-1] == a[1:])),
                lag1=float(np.corrcoef(f[:-1], f[1:])[0, 1]) if np.std(f[:-1])>0 and np.std(f[1:])>0 else 0.,
                bit_one_rate=float(np.unpackbits(a).mean()))


def center_slice(data, n):
    if len(data) < n + 2 * WINDOW:
        raise ValueError('Control stream too short for interior matched-length sample')
    start = (len(data)-n)//2
    return data[start:start+n]


def controls(data, n=N):
    if len(data) < n + 2*WINDOW:
        raise ValueError('Source too short')
    seed = hashlib.sha256(data).digest()
    # Public deterministic experimental key/nonce; never used for target data.
    key = hashlib.sha256(b'MDRS lab AES key' + seed).digest()
    iv = hashlib.sha256(b'MDRS lab AES iv' + seed).digest()[:16]
    enc = Cipher(algorithms.AES(key), modes.CTR(iv)).encryptor()
    source = center_slice(data, n)
    yield 'aes_ctr', enc.update(source) + enc.finalize()
    yield 'shake256', hashlib.shake_256(b'MDRS lab control'+seed).digest(n)
    c = zlib.compressobj(6, wbits=-15)
    makers = {'deflate': lambda: c.compress(data)+c.flush(),
              'xz': lambda: lzma.compress(data, preset=1),
              'bzip2': lambda: bz2.compress(data, compresslevel=5),
              'brotli': lambda: brotli.compress(data, quality=4),
              'lz4': lambda: lz4.frame.compress(data)}
    for family, maker in makers.items():
        blob = maker()
        if len(blob) >= n + 2*WINDOW:
            yield family, center_slice(blob, n)


def summarize(target, groups):
    """Count reference min/max inclusions, NOT a probability or classifier."""
    result = {}
    for family, rows in groups.items():
        if not rows:
            continue
        ranges = {k: [min(r[k] for r in rows), max(r[k] for r in rows)] for k in target}
        outside = [k for k, (lo, hi) in ranges.items() if not lo <= target[k] <= hi]
        result[family] = dict(n=len(rows), outside=outside, ranges=ranges)
    return result


def leave_one_out(groups):
    """Show expected envelope misses for known same-family samples.
    No training/validation claim: descriptive internal calibration only.
    """
    return {family: [len(summarize(row, {family: rows[:i]+rows[i+1:]})[family]['outside'])
                     for i,row in enumerate(rows)]
            for family,rows in groups.items() if len(rows)>1}


def run(captures, sources, reference):
    refs = json.loads(reference.read_text())['records']
    targets = {}
    provenance = []
    def consume(label, body):
        if label.startswith('tormentor-tormentor_ble_'):
            if len(body) != N:
                raise ValueError('Unexpected Control Pod size')
            v = dict(sha256=digest(body), features=features(body))
            if label in targets and targets[label] != v:
                raise ValueError('Conflicting target')
            targets[label] = v
    for cap in captures:
        with cap.open("rb") as f:
            raw = f.read(LIMIT+1)
        r = review(raw, refs, component_observer=consume)
        provenance.append(r['capture_sha256'])
    if len(targets) != 2 or len(set(provenance)) != 2:
        raise ValueError('Two distinct verified versions/captures required')
    groups = defaultdict(list)
    source_rows = []
    seen = set()
    for path in sources:
        with path.open('rb') as f:
            data = f.read(MAX_SOURCE)
        if not data.startswith(b'\x7fELF') and not data.startswith(b'MZ'):
            raise ValueError(f'Not ELF/PE: {path.name}')
        h = digest(data)
        if h in seen:
            raise ValueError('Duplicate control source')
        seen.add(h)
        row = dict(name=path.name, prefix_bytes=len(data), prefix_sha256=h, families=[])
        for family, sample in controls(data):
            if len(sample) != N:
                raise ValueError('Control length mismatch')
            groups[family].append(features(sample))
            row['families'].append(family)
        source_rows.append(row)
    if len(source_rows)<6:
        raise ValueError('At least six distinct source files required')
    if any(len(groups[f])<6 for f in FAMILIES):
        raise ValueError('Insufficient controls for one or more families')
    for target in targets.values():
        target['comparison'] = summarize(target['features'], groups)
    return dict(schema=1, status='DESCRIPTIVE_ONLY', bytes_per_sample=N,
                environment={"python": platform.python_version(), "platform": platform.system(),
                             "machine": platform.machine(), "zlib": zlib.ZLIB_RUNTIME_VERSION,
                             "packages": {n: importlib.metadata.version(n) for n in ("numpy", "cryptography", "brotli", "lz4")}},
                leave_one_source_out=leave_one_out(groups),
                window_bytes=WINDOW, captures=provenance, control_sources=source_rows,
                control_features=dict(groups), targets=targets,
                limitations=['Host executable corpus, not target MCU corpus',
                             'Finite empirical ranges are descriptive, not confidence intervals',
                             'Unmodeled compressors/ciphers may overlap; no cipher identification',
                             'Control samples from same sources are dependent across families',
                             'No target body export or device access'])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, action='append', required=True)
    p.add_argument('--source', type=Path, action='append', required=True)
    p.add_argument('--reference', type=Path, default=Path(__file__).with_name('xterra_inner_body_v057.json'))
    p.add_argument('-o', '--output', type=Path, required=True)
    args = p.parse_args()
    r = run(args.capture, args.source, args.reference)
    args.output.write_text(json.dumps(r, indent=2, allow_nan=False)+'\n')

if __name__ == '__main__':
    main()
