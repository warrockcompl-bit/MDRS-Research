#!/usr/bin/env python3
"""Read-only audit: distinguish host labels from actual packaged component IDs."""
import argparse, json, re
from pathlib import Path
from analyze import sha, minelab

LABELS = ('TORMENTOR_MODEL_1', 'TORMENTOR_MODEL_2', 'TMTRCP01', 'TMTRCP02',
          'X-TERRA PRO 2', 'X-TERRA ELITE', 'speculativeXTerraPro2',
          'firmware_file_catalog.json', 'compatibleControlPodHardwareVersion',
          'auroraHardwareVersion', 'mbuBlockIndex', 'cpuAppBlockIndex', 'cpuNetBlockIndex')


def occurrences(data, label):
    """Literal case-insensitive byte matches; offsets are not code references."""
    return {encoding: [m.start() for m in re.finditer(re.escape(label.encode(encoding)), data, re.I)]
            for encoding in ('ascii', 'utf-16le')}


def inventory(data, packages):
    ranges = [(p['offset'], p['offset'] + p['bytes']) for p in packages]
    markers = {}
    for label in LABELS:
        hits = occurrences(data, label)
        markers[label] = {encoding: {'inside_packages': [i for i in offsets if any(a <= i < b for a,b in ranges)],
                                     'outside_packages': [i for i in offsets if not any(a <= i < b for a,b in ranges)]}
                          for encoding, offsets in hits.items()}
    return {'markers': markers,
            'packages': [{'offset':p['offset'], 'component_ids':[c['id'] for c in p['components']]} for p in packages],
            'limitations':'Byte markers are not proof of runtime support or commercial model mapping. Component IDs come only from parsed MLBB headers; no plaintext or device access.'}


def inspect(path, expected):
    data = path.read_bytes()
    digest = sha(data)
    if digest != expected:
        raise ValueError('input SHA-256 differs from baseline')
    packages = minelab(data)
    if not all(c['crc_pass'] for p in packages for c in p['components']):
        raise ValueError('component integrity failure')
    return {'file':path.name, 'sha256':digest, **inventory(data, packages)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('files', nargs='+', type=Path)
    p.add_argument('-o', type=Path)
    a=p.parse_args()
    baseline={r['file']:r['file_stats']['sha256'] for r in json.loads(Path(__file__).with_name('results.json').read_text())}
    out=json.dumps([inspect(f, baseline[f.name]) for f in a.files],indent=2)+'\n'
    if a.o: a.o.write_text(out, encoding='utf-8')
    else: print(out,end='')

if __name__=='__main__': main()
