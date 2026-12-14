#!/usr/bin/env python3
"""Offline metadata-only USB capture inventory. No capture, device I/O or replay."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
from xterra_inventory_review import review as review_inventory

FIELDS = ('frame.number', 'frame.section_number', 'frame.interface_id',
          'usb.bus_id', 'usb.device_address', 'usb.idVendor', 'usb.idProduct',
          'usb.endpoint_address', 'usb.transfer_type', 'usb.data_len',
          'frame.len', 'frame.cap_len')
LIMIT = 128 * 1024 * 1024
MAX_ROWS = 250_000
INVENTORY_LIMIT = 1024 * 1024
KNOWN = {0x1320, 0x1321}


def number(value, maximum, optional=False):
    if optional and value == '':
        return None
    if not re.fullmatch(r'(?:[0-9]+|0[xX][0-9a-fA-F]+)', value):
        raise ValueError('Non-scalar or invalid numeric field')
    n = int(value, 16 if value.lower().startswith('0x') else 10)
    if not 0 <= n <= maximum:
        raise ValueError('Numeric field outside range')
    return n


@dataclass(frozen=True)
class Row:
    frame: int
    key: tuple
    vendor: int | None
    product: int | None
    endpoint: int | None
    transfer: int | None
    data_len: int | None
    truncated: bool


def parse_rows(lines):
    previous = 0
    for index, line in enumerate(lines):
        if index >= MAX_ROWS:
            raise ValueError('Too many USB records')
        v = line.rstrip('\r\n').split('\t')
        if len(v) != len(FIELDS):
            raise ValueError('Unexpected field count')
        f, sec, interface, bus, address, vid, pid, ep, transfer, data_len, size, captured = [
            number(x, maximum, optional) for x, (maximum, optional) in zip(v, (
                (2**32-1, False), (2**32-1, True), (2**32-1, True),
                (65535, False), (127, False), (65535, True), (65535, True),
                (255, True), (255, True), (2**32-1, True),
                (2**32-1, False), (2**32-1, False)))]
        if f <= previous or captured > size or (vid is None) != (pid is None):
            raise ValueError('Inconsistent capture metadata')
        previous = f
        yield Row(f, (sec, interface, bus, address), vid, pid, ep, transfer,
                  data_len, captured < size)


def review(rows):
    # Only numeric metadata, never payload, timestamps, USB strings or URB IDs.
    descriptors = defaultdict(set)
    for r in rows:
        if r.vendor is not None:
            descriptors[r.key].add((r.vendor, r.product))
    candidates = []
    target_rows = defaultdict(list)
    target_keys = {key for key, ids in descriptors.items() if any(v == 0x1C6E for v, _ in ids)}
    for r in rows:
        if r.key in target_keys:
            target_rows[r.key].append(r)
    for key, ids in sorted(descriptors.items(), key=lambda item: tuple(-1 if x is None else x for x in item[0])):
        if not any(v == 0x1C6E for v, _ in ids):
            continue
        target = target_rows[key]
        evidence = [r.frame for r in target if r.vendor == 0x1C6E]
        scope_ok = len(ids) == 1 and key[3] != 0 and key[0] is not None and key[1] is not None
        # A numeric address can be reused even with identical descriptors. This
        # report cannot authorize payload sharing or infer a continuous session.
        selected = [r for r in target if r.frame >= min(evidence)] if scope_ok else []
        endpoints = Counter((r.endpoint, r.transfer, r.data_len) for r in selected)
        candidates.append({'section': key[0], 'interface': key[1], 'bus': key[2], 'address': key[3],
                           'host_pid_candidates': sorted(f'{p:04X}' for v, p in ids if v == 0x1C6E),
                           'known_host_pid': any(v == 0x1C6E and p in KNOWN for v, p in ids),
                           'descriptor_frames': evidence, 'conflicting_identity': len(ids) > 1,
                           'metadata_scope_available': scope_ok, 'frames_after_first_descriptor': len(selected),
                           'truncated_frames': sum(r.truncated for r in selected),
                           'endpoint_transfer_lengths': [dict(endpoint=e, transfer=t, data_len=n, count=c)
                               for (e,t,n), c in sorted(endpoints.items(), key=lambda item: tuple(-1 if x is None else x for x in item[0]))]})
    return {'schema': 1, 'status': 'CANDIDATES' if candidates else 'NO_MINELAB_DESCRIPTOR',
            'candidates': candidates, 'payload_exported': False, 'native_link_verified': False,
            'continuous_session_verified': False}


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate inventory key')
        result[key] = value
    return result


def load_inventory(source):
    """Read once: digest covers exactly the JSON subsequently validated."""
    with source.open('rb') as stream:
        raw = stream.read(INVENTORY_LIMIT + 1)
    if not raw or len(raw) > INVENTORY_LIMIT:
        raise ValueError('Invalid inventory size')
    inventory = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=_unique_object)
    review_inventory(inventory)
    return inventory, hashlib.sha256(raw).hexdigest()


def correlate_inventory(inventory, capture):
    """Compare independent metadata. Never identify a physical unit or authorize I/O."""
    checked = review_inventory(inventory)
    pids = set()
    for row in inventory['candidates']:
        if row['minelab_vid'] and row['stable'] and row['disappeared_after_disconnect']:
            tokens = row['model'].split('&')
            candidates = [token[4:] for token in tokens if token.startswith('PID_')]
            # No identity assumption for incomplete/ambiguous model tokens.
            if tokens.count('VID_1C6E') == 1 and sum(t.startswith('VID_') for t in tokens) == 1 and len(candidates) == 1:
                pids.add(candidates[0])
    scopes = capture['candidates']
    matches = [c for c in scopes if pids.intersection(c['host_pid_candidates'])]
    usable = [c for c in matches if c['metadata_scope_available'] and not c['truncated_frames']]
    # Even one match does not disambiguate an additional Minelab scope. A reset
    # can change PID/address, so refuse to infer an uninterrupted session.
    if not pids:
        status = 'INVENTORY_INCONCLUSIVE'
    elif not scopes:
        status = 'CAPTURE_NO_DESCRIPTOR'
    elif not matches:
        status = 'PID_MISMATCH'
    elif len(pids) != 1 or len(scopes) != 1:
        status = 'AMBIGUOUS_SCOPE'
    elif not usable:
        status = 'SCOPE_INCOMPLETE_OR_TRUNCATED'
    else:
        status = 'PID_SCOPE_MATCH'
    selected = None
    if status == 'PID_SCOPE_MATCH':
        selected = {key: usable[0][key] for key in ('section', 'interface', 'bus', 'address')}
    return {'status': status, 'inventory_assessment': checked.get('assessment'),
            'associated_inventory_pids': sorted(pids), 'capture_scope_count': len(scopes),
            'matching_scope_count': len(matches), 'candidate_scope': selected,
            'physical_identity_verified': False, 'continuous_session_verified': False,
            'native_link_verified': False, 'payload_export_authorized': False}


def inspect_capture(source, tshark, inventory_source=None):
    inventory = load_inventory(inventory_source) if inventory_source is not None else None
    # Snapshot makes the digest and dissected bytes identical. No shell invocation.
    with tempfile.TemporaryDirectory(prefix='mdrs-usb-') as temp:
        snap = Path(temp) / 'input.pcapng'
        digest = hashlib.sha256()
        total = 0
        with source.open('rb') as src, snap.open('wb') as dst:
            while chunk := src.read(1024 * 1024):
                total += len(chunk)
                if total > LIMIT:
                    raise ValueError('Capture exceeds 128 MiB')
                digest.update(chunk)
                dst.write(chunk)
        if not total:
            raise ValueError('Empty capture')
        cmd = [str(tshark), '-n', '-r', str(snap), '-Y', 'usb', '-T', 'fields',
               '-E', 'separator=/t', '-E', 'occurrence=a']
        for field in FIELDS:
            cmd.extend(('-e', field))
        out = Path(temp) / 'fields.tsv'
        with out.open('wb') as stream:
            result = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=stream,
                                    stderr=subprocess.DEVNULL, timeout=120, check=False)
        if result.returncode or out.stat().st_size > LIMIT:
            raise ValueError('TShark failed or metadata exceeded limit')
        with out.open(encoding='ascii', newline='') as stream:
            rows = list(parse_rows(stream))
        report = review(rows)
        report.update(capture_sha256=digest.hexdigest(), capture_bytes=total)
        if inventory is not None:
            obj, digest = inventory
            report['inventory_correlation'] = correlate_inventory(obj, report)
            report['inventory_sha256'] = digest
        return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('capture', type=Path)
    p.add_argument('--tshark', required=True, type=Path, help='Explicit installed TShark executable')
    p.add_argument('--inventory', type=Path, help='Optional earlier schema-3 inventory JSON')
    p.add_argument('--output', required=True, type=Path, help='New JSON file; never overwritten')
    args = p.parse_args()
    try:
        report = inspect_capture(args.capture, args.tshark.resolve(strict=True), args.inventory)
        with args.output.open('x', encoding='utf-8') as stream:
            json.dump(report, stream, indent=2)
            stream.write('\n')
    except (OSError, ValueError, TypeError, RecursionError, subprocess.SubprocessError) as e:
        p.exit(2, f'Capture review failed: {type(e).__name__}\n')


if __name__ == '__main__':
    main()
