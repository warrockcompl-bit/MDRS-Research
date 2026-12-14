#!/usr/bin/env python3
"""Conditional radio-body framing identifiability; no firmware bytes or device I/O."""
import argparse
import hashlib
import json
from math import isqrt
from pathlib import Path
from zipfile import ZipFile

ZIP_SHA = '251c63742f6e505baebaf0df9c0d534de1c2f32703494aaef3ee1369ca92fc3d'
# Independent prior report: research/evidence/nrf-radio-structure-20261207/README.md
# Full identities also recorded in xterra_update_capture_v191.json.
EXPECTED = {
    'CPUAPP': (967696, '041511bca00c7839b98d85eb603518a18d7b1b5f74848a33217bf8fdcb231765'),
    'CPUNET': (263184, '167e109da02e749315b45590e9696ad06a64a6ae1fa1eea6ec3c54d6a78b9835'),
}
CAPTURE_SHA = {
    '8d53a8e4a5ccf4cf08afdba3fdebac2917df67137932c0f4d99815ddcea51e70',
    '6d8deb2aaa2bbc1392349058a246f9f6de8298bcf283df5dc2cbbfd1a096c3a0',
}
PAGES = tuple(1 << i for i in range(8, 17))
NET_FLASH, APP_FLASH = 262144, 1048576


def require(condition, label):
    if not condition:
        raise ValueError(label)


def read_inputs(path):
    require(hashlib.sha256(path.read_bytes()).hexdigest() == ZIP_SHA, 'archive SHA-256')
    with ZipFile(path) as z:
        require(z.testzip() is None, 'ZIP CRC')
        names = z.namelist()
        require(len(names) == len(set(names)), 'duplicate member')
        manifest = json.loads(z.read('SHA256SUMS.json'))
        require(set(manifest) == set(names) - {'SHA256SUMS.json'}, 'manifest coverage')
        for name, digest in manifest.items():
            require(hashlib.sha256(z.read(name)).hexdigest() == digest, f'member hash: {name}')
        data = json.loads(z.read('results.json'))
    sessions = data['sessions']
    require(len(sessions) == 2 and {s['capture_sha256'] for s in sessions} == CAPTURE_SHA, 'capture identities')
    for session in sessions:
        pairs = [(c['component'], (c['body_bytes'], c['body_sha256'])) for c in session['components'] if c['component'] in EXPECTED]
        require(len(pairs) == 2 and dict(pairs) == EXPECTED, 'radio-body identities')
    return {k: v[0] for k, v in EXPECTED.items()}, len(manifest)


def encoded_size(n, p, t, h):
    return n + ((n + p - 1) // p) * t + h


def inverse_partial(wire, p, t, h):
    """Invert by division; reject the gaps created by per-record overhead."""
    if wire < h:
        return None
    q, r = divmod(wire - h, p + t)
    if r == 0:
        return q * p
    return q * p + r - t if r > t else None


def inverse_binary(wire, p, t, h, limit):
    """Independent monotone search for the same integer length."""
    lo, hi = 0, limit + 1
    while lo < hi:
        mid = (lo + hi) // 2
        if encoded_size(mid, p, t, h) < wire:
            lo = mid + 1
        else:
            hi = mid
    return lo if lo <= limit and encoded_size(lo, p, t, h) == wire else None


def divisors(n):
    return {d for i in range(1, isqrt(n) + 1) if n % i == 0 for d in (i, n // i)}


def analyze(lengths):
    a, n = lengths['CPUAPP'], lengths['CPUNET']
    delta = a - n
    require(delta > 0, 'positive size difference')
    full = [(p, t) for p in PAGES for t in range(1, 65) if delta % (p + t) == 0]
    full2 = [(p, d-p) for p in PAGES for d in sorted(divisors(delta)) if 1 <= d-p <= 64]
    require(full == full2, 'independent divisor enumeration')
    # Full-page positive-overhead model is impossible regardless of common header size.
    candidates = []
    inversions_checked = 0
    for p in PAGES:
        require(NET_FLASH % p == 0, 'assumed network payload full-page alignment')
        for t in range(65):
            h = n - encoded_size(NET_FLASH, p, t, 0)
            if h < 0:
                continue
            x = inverse_partial(a, p, t, h)
            if x is not None and x > APP_FLASH:
                x = None
            require(x == inverse_binary(a, p, t, h, APP_FLASH), 'independent inverse')
            inversions_checked += 1
            if x is None or x == 0:
                continue
            require(encoded_size(x, p, t, h) == a and encoded_size(NET_FLASH, p, t, h) == n, 'forward reconstruction')
            candidates.append({'page': p, 'overhead': t, 'fixed': h, 'app_payload': x, 'net_payload': NET_FLASH, 'app_tail': x % p})
    return {
        'lengths': lengths, 'difference': delta,
        'full_record_positive_overhead_pairs': full,
        'full_record_pairs_checked': len(PAGES) * 64,
        'partial_inverse_crosschecks': inversions_checked,
        'partial_models': len(candidates),
        'partial_positive_overhead_models': sum(c['overhead'] > 0 for c in candidates),
        'positive_overhead_full_app_models': sum(c['overhead'] > 0 and c['app_tail'] == 0 for c in candidates),
        'examples': [c for c in candidates if (c['page'], c['overhead']) in {(2048, 0), (2048, 8), (4096, 8), (4096, 16)}],
        'models_by_page': {str(p): sum(c['page'] == p for c in candidates) for p in PAGES},
        'documented_erase_page_2048_max_overhead_if_net_full': (n - NET_FLASH) // (NET_FLASH // 2048),
        'scope': 'Lengths only; assumptions do not establish actual record boundaries, encryption, or decoded firmware.',
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive', type=Path)
    p.add_argument('-o', '--output', type=Path, required=True)
    args = p.parse_args()
    lengths, members = read_inputs(args.archive)
    result = analyze(lengths)
    result['input_archive_sha256'] = ZIP_SHA
    result['manifest_members_verified'] = members
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
