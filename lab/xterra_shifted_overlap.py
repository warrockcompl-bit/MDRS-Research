#!/usr/bin/env python3
"""Exact all-byte-offset overlap of the two reference-matched Control Pod bodies.

This is not a decoder, classifier, cryptographic attack or device interface.
Only aggregate counts, lengths and input hashes are retained. The capture
reader is reused unchanged; no USB payload or firmware bytes are exported.
"""
import argparse
import json
from pathlib import Path

from xterra_update_capture import digest, review
from xterra_wire_review import LIMIT

ROOT = Path(__file__).resolve().parent
CONTROL = ('tormentor-tormentor_ble_rev1-1.69.0+680',
           'tormentor-tormentor_ble_rev1-1.79.0+734')
RADIO = ('tormentor-BT-CPUAPP-3.3.4', 'tormentor-BT-CPUNET-3.3.4')
SIZE = 787456
MAX_IMAGE = 1024 * 1024
LENGTHS = (4, 5, 6, 7, 8)


def overlap(a, b):
    """Count distinct exact common byte windows, irrespective of alignment.

    Window counts are not counts of matching positions. If no window of
    length 8 is shared, shorter scans can establish the exact maximum (if
    at least one of lengths 4..7 is shared). Otherwise only a bound is given.
    """
    if not (0 < len(a) <= MAX_IMAGE and 0 < len(b) <= MAX_IMAGE):
        raise ValueError('Image size outside bounded overlap experiment')
    counts = {}
    for k in LENGTHS:
        left = {a[i:i+k] for i in range(len(a)-k+1)}
        shared = {v for i in range(len(b)-k+1) if (v := b[i:i+k]) in left}
        counts[str(k)] = len(shared)
    longest = max((k for k in LENGTHS if counts[str(k)]), default=None)
    if longest is None:
        bound = {'kind': 'UPPER_BOUND', 'bytes': min(3, len(a), len(b))}
    elif longest == LENGTHS[-1]:
        bound = {'kind': 'LOWER_BOUND', 'bytes': longest}
    else:
        bound = {'kind': 'EXACT', 'bytes': longest}
    return {'distinct_shared_windows': counts, 'longest_match': bound}


def run(captures, reference):
    if len(captures) != 2:
        raise ValueError('Expected exactly two original captures')
    reference_data = reference.read_bytes()
    refs = json.loads(reference_data)['records']
    observed, inputs = {}, []
    for cap in captures:
        local = {}
        def consume(label, body):
            if label in local:
                raise ValueError('Duplicate component within capture')
            local[label] = body
        with cap.open('rb') as f:
            result = review(f.read(LIMIT+1), refs, component_observer=consume)
        if set(local).intersection(CONTROL) not in ({CONTROL[0]}, {CONTROL[1]}) or set(local).difference(CONTROL) != set(RADIO):
            raise ValueError('Unexpected component set')
        if not result['all_reference_matches']:
            raise ValueError('Component failed reference verification')
        for label, blob in local.items():
            if label in observed and observed[label] != blob:
                raise ValueError('Conflicting component')
            observed[label] = blob
        inputs.append({'sha256': result['capture_sha256'], 'packets': result['packets'], 'components': sorted(local)})
    if len({x['sha256'] for x in inputs}) != 2 or set(observed) != set(CONTROL+RADIO):
        raise ValueError('Missing distinct reference-matched control versions')
    a, b = [observed[k] for k in CONTROL]
    if len(a) != SIZE or len(b) != SIZE:
        raise ValueError('Unexpected Control Pod size')
    return {'schema': 1, 'status': 'EXACT_OVERLAP_OBSERVATIONS_ONLY',
            'reference_sha256': digest(reference_data), 'captures': inputs,
            'images': {label: {'bytes': len(observed[label]), 'sha256': digest(observed[label])} for label in sorted(observed)},
            'control_comparison': overlap(a, b),
            'radio_full_equality_positive_control': {label: True for label in RADIO},
            'limitations': ['Counts are distinct windows at all byte offsets, including unaligned offsets.',
                            'Identical byte runs alone do not establish executable semantics.',
                            'No conclusion about cipher, compression, keys or underlying plaintext equivalence.',
                            'No original USB or firmware payload exported.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('captures', nargs=2, type=Path)
    parser.add_argument('--reference', type=Path, default=ROOT/'xterra_inner_body_v057.json')
    parser.add_argument('-o', '--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(run(args.captures, args.reference), indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
