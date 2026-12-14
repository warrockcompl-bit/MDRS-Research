#!/usr/bin/env python3
"""Read-only inventory of radio-related labels and packaged component sizes."""
import argparse, json, re
from pathlib import Path
from analyze import sha, minelab

MARKERS = (b'NORDIC_BLUETOOTH_LE_GATEWAY', b'NORDIC_BLUETOOTH_LE_AUDIO_SINK',
           b'NORDIC_BLUETOOTH_LE_WARM', b'nRF5340', b'CPUAPP', b'CPUNET')
FLASH = {'GLA1': 1024 * 1024, 'GLN1': 256 * 1024}

def marker_offsets(data, marker):
    return [m.start() for m in re.finditer(re.escape(marker), data, re.I)]

def compare_capacity(component):
    role = component['id'][-4:]
    if role not in FLASH:
        return None
    n = component['payload']['bytes']
    return {'id': component['id'], 'packaged_bytes': n,
            'candidate_flash_capacity_bytes': FLASH[role],
            'packaged_minus_capacity_bytes': n - FLASH[role],
            'mapping': 'inferred from component suffix; not a verified memory map'}

def inspect(path, expected_hash):
    data = path.read_bytes()
    digest = sha(data)
    if digest != expected_hash:
        raise ValueError('input differs from baseline')
    return {'file': path.name, 'sha256': digest,
            'markers': {m.decode(): marker_offsets(data, m) for m in MARKERS},
            'packages': [{'offset': p['offset'], 'radio_candidates': [x for c in p['components'] if (x := compare_capacity(c)) is not None]} for p in minelab(data)],
            'limitations': 'Labels are evidence of host code, not runtime selection. Packaged size is not flash occupancy. No plaintext or main detector MCU identified.'}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', nargs='+', type=Path)
    parser.add_argument('-o', type=Path)
    args = parser.parse_args()
    baseline = {r['file']: r['file_stats']['sha256'] for r in json.loads(Path(__file__).with_name('results.json').read_text())}
    reports = [inspect(p, baseline[p.name]) for p in args.files]
    out = json.dumps(reports, indent=2)+'\n'
    if args.o: args.o.write_text(out)
    else: print(out, end='')
if __name__ == '__main__': main()
