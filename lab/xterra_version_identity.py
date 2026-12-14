#!/usr/bin/env python3
"""Offline correlate observed version suffix with preserved package labels.
Never assert that the installed flash bytes match an archived package digest.
"""
import argparse
import hashlib
import json
from pathlib import Path
from xterra_session_review import read_session, correlate
from xterra_version_transport import version_fields, StartupReportStream
from xterra_wire_review import review, ReportStream, LIMIT

REFERENCE = Path(__file__).with_name('xterra_reference_hashes_v051.json')


def summarize(raw, reference_bytes):
    ref = json.loads(reference_bytes)
    base, messages = read_session(raw)
    pairs, _, unresolved = correlate(messages)
    versions = {}
    for req, resp in pairs:
        if req.route not in ('direct', 'wrapped') or req.selector != 3:
            continue
        if req.route in versions:
            raise ValueError('Repeated version transaction')
        ver, suffix = version_fields(resp.payload)
        versions[req.route] = {'version_candidate':ver, 'suffix_u16be':suffix}
    matches = []
    if 'direct' in versions:
        v = versions['direct']
        candidate = f"{v['version_candidate']}+{v['suffix_u16be']}"
        matches = [p['label'] for p in ref['reference_packages']
                   if p['label'].rsplit('-', 1)[-1] == candidate]
    return {'schema':1, 'capture_sha256':base['capture_sha256'],
            'reference_sha256':hashlib.sha256(reference_bytes).hexdigest(),
            'versions':versions, 'direct_package_label_matches':matches,
            'unresolved_frames':len(unresolved),
            'installed_image_hash_verified':False,
            'native_io':False, 'raw_payload_exported':False}


def startup_replay(raw):
    """Every captured IN report boundary, compare strict and startup-aware replay."""
    reports = []
    review(raw, report_sink=lambda p,e,d: reports.append(d) if e==129 else None)
    original = ReportStream()
    expected = []
    partial = []
    for report in reports:
        partial.append(original.incomplete)
        expected.append(original.feed(report))
    strict_failures = recovered = 0
    discarded_lengths = []
    for i in range(len(reports)):
        strict = ReportStream()
        try:
            for report in reports[i:]: strict.feed(report)
        except ValueError:
            strict_failures += 1
        startup = StartupReportStream()
        got = tuple(frame for report in reports[i:] for frame in startup.feed(report))
        want = tuple(frame for frames in expected[i:] for frame in frames)
        if partial[i]: want = want[1:]
        if got != want:
            raise ValueError('Startup replay differs from full capture')
        if startup.discarded_bytes:
            recovered += 1
            discarded_lengths.append(startup.discarded_bytes)
    return {'inbound_report_boundaries':len(reports), 'midframe_boundaries':sum(partial),
            'strict_failures':strict_failures, 'recovered_initial_prefixes':recovered,
            'discarded_prefix_bytes':discarded_lengths,
            'exact_complete_frame_replays':len(reports)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('capture', type=Path)
    args = ap.parse_args()
    with args.capture.open('rb') as f: raw = f.read(LIMIT+1)
    result = summarize(raw, REFERENCE.read_bytes())
    result['startup_replay'] = startup_replay(raw)
    print(json.dumps(result, indent=2))

if __name__ == '__main__': main()
