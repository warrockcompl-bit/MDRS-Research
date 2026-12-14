"""Read-only catalog provenance and relocation-backed path reference audit."""
import argparse
import json
import re
import zipfile
from pathlib import Path
from analyze import sha
from catalog_trace import section, relocations, references
from nokta_family_audit import FAMILIES, unique_member
from updater_pe import PE

BASE = 'https://source.noktadetectors.com/'
LABELS = {
    'score': ('_score_customer_softwares/', '_score_customer_softwares/available_softwares_SCORE.txt', 'SCORE_software/'),
    'legend': ('_the_legend_customer_softwares/', '_the_legend_customer_softwares/available_softwares_THE_LEGEND.txt', 'THE_LEGEND_software/'),
}


def parse_catalog(text):
    """Parse the observed semicolon-delimited form, preserving version spelling.
    The non-version token 'no' is retained, not assigned a meaning.
    Reject unknown syntax instead of treating HTML/error responses as catalogs.
    """
    if len(text) > 65536 or not text.rstrip().endswith(';'):
        raise ValueError('unexpected catalog size or missing terminator')
    tokens = [x.strip() for x in text.strip().split(';')[:-1]]
    if not tokens or any(not x for x in tokens):
        raise ValueError('empty token')
    versions = [x for x in tokens if re.fullmatch(r'v[0-9]{1,4}\.[0-9]{1,4}', x)]
    others = [x for x in tokens if x not in versions]
    if not versions or any(x != 'no' for x in others) or len(tokens) != len(set(tokens)):
        raise ValueError('unexpected or duplicated catalog token')
    return {'tokens': tokens, 'versions': versions, 'other_tokens': others}


def inspect(root, family, snapshot):
    file, member = FAMILIES[family]
    with zipfile.ZipFile(root / file) as z:
        data = unique_member(z, member)
    pe = PE(data)
    r, n = pe.directory(5)
    off = pe.off(r)
    rel = relocations(data[off:off+n], pe.base)
    raw, rb = section(pe, '.rdata')
    code, cb = section(pe, '.text')
    labels = (BASE, *LABELS[family], 'valid_program_versions_win.txt',
              '1version_changed_slot(QString)', '1download_finished(QNetworkReply*)')
    refs = {label: references(raw, rb, code, cb, rel, label) for label in labels}
    if any(not v for v in refs.values()):
        raise ValueError('missing expected reference')
    entry = snapshot[family]
    if entry['url'] != BASE + LABELS[family][1]:
        raise ValueError('catalog URL mismatch')
    return {'updater_sha256': sha(data), 'references': refs,
            'catalog_url': entry['url'], 'catalog': parse_catalog(entry['text']),
            'snapshot_provenance': entry['provenance'],
            'firmware_binary_downloaded': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--snapshot', type=Path, default=Path(__file__).with_name('catalog_snapshot_v034.json'))
    p.add_argument('-o', type=Path, required=True)
    a = p.parse_args()
    snapshot = json.loads(a.snapshot.read_text(encoding='utf-8'))
    report = {k: inspect(a.root, k, snapshot) for k in LABELS}
    a.o.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')

if __name__ == '__main__':
    main()
