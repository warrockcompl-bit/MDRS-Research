#!/usr/bin/env python3
"""Evaluate the v197 descriptive format envelopes on source-held-out samples.
No device access, target decoding, classification of the opaque target, or firmware export.
"""
import argparse
from collections import Counter
import hashlib
import importlib.metadata
import platform
import zlib
import json
import math
from pathlib import Path

THRESHOLDS = (0, 1, 2, 3)
FAMILIES = ('aes_ctr', 'shake256', 'deflate', 'xz', 'bzip2', 'brotli', 'lz4')
FEATURES = ('byte_chi2', 'window_chi2_mean', 'window_chi2_p95',
            'nibble_pair_chi2', 'adjacent_equal_rate', 'lag1', 'bit_one_rate')
MAX_SOURCE = 8 * 1024 * 1024


def check_features(row):
    if set(row) != set(FEATURES) or any(type(v) not in (int, float) or not math.isfinite(v) for v in row.values()):
        raise ValueError('Invalid feature vector')
    return row


def groups_from_report(report):
    sources = report['control_sources']
    if report['schema'] != 1 or report['bytes_per_sample'] != 787456:
        raise ValueError('Unexpected v197 report schema or sample length')
    if len(sources) < 6 or len({s['prefix_sha256'] for s in sources}) != len(sources):
        raise ValueError('Missing or duplicated control sources')
    groups = report['control_features']
    if set(groups) != set(FAMILIES):
        raise ValueError('Unexpected control families')
    for s in sources:
        if set(s['families']) != set(FAMILIES) or len(s['families']) != len(FAMILIES):
            raise ValueError('Unbalanced source layout: cannot safely align rows')
    for rows in groups.values():
        if len(rows) != len(sources):
            raise ValueError('Unbalanced control group')
        for row in rows:
            check_features(row)
    return sources, groups


def ranges(groups):
    return {f: {k: (min(r[k] for r in rows), max(r[k] for r in rows)) for k in FEATURES}
            for f, rows in groups.items() if rows}


def candidates(row, envelopes, max_misses):
    check_features(row)
    return sorted(f for f, limits in envelopes.items()
                  if sum(not lo <= row[k] <= hi for k, (lo, hi) in limits.items()) <= max_misses)


def outcome(family, predicted):
    if not predicted:
        return 'abstain_no_candidate'
    if len(predicted) == 1:
        return 'unique_correct' if predicted[0] == family else 'unique_wrong'
    return 'ambiguous_includes_truth' if family in predicted else 'ambiguous_excludes_truth'


def evaluate(cases):
    result = {}
    for threshold in THRESHOLDS:
        predictions = []
        for source, family, row, envelopes in cases:
            predicted = candidates(row, envelopes, threshold)
            predictions.append(dict(source=source, truth=family, candidates=predicted,
                                    outcome=outcome(family, predicted)))
        by_family = {f: dict(Counter(p['outcome'] for p in predictions if p['truth']==f)) for f in FAMILIES}
        result[str(threshold)] = dict(total=len(predictions), outcomes=dict(Counter(p['outcome'] for p in predictions)),
                                      by_family=by_family, cases=predictions)
    return result


def run(report, holdout_paths=()):
    sources, groups = groups_from_report(report)
    loo = []
    for i, source in enumerate(sources):
        # Remove every family generated from the same source; no cross-family leakage.
        envelopes = ranges({f: rows[:i] + rows[i+1:] for f, rows in groups.items()})
        loo.extend((source['name'], f, groups[f][i], envelopes) for f in FAMILIES)
    fit = ranges(groups)
    external = []
    provenance = []
    if holdout_paths:
        from xterra_format_controls import controls, features, N
        seen = {s['prefix_sha256'] for s in sources}
        for path in holdout_paths:
            with Path(path).open('rb') as stream:
                data = stream.read(MAX_SOURCE)
            # ELF64 little-endian e_machine=EM_X86_64. This is a separate host corpus, NOT MCU.
            if len(data) < 20 or data[:6] != b'\x7fELF\x02\x01' or data[18:20] != b'\x3e\x00':
                raise ValueError(f'Expected x86-64 ELF: {path}')
            digest = hashlib.sha256(data).hexdigest()
            if digest in seen:
                raise ValueError(f'Duplicate source prefix: {path}')
            seen.add(digest)
            row = dict(name=Path(path).name, prefix_sha256=digest, prefix_bytes=len(data), families=[], features={})
            for family, sample in controls(data, N):
                vector = features(sample)
                row['features'][family] = vector
                external.append((row['name'], family, vector, fit))
                row['families'].append(family)
            provenance.append(row)
    targets = {label: {str(t): candidates(target['features'], fit, t) for t in THRESHOLDS}
               for label, target in report['targets'].items()}
    return dict(schema=1, status='DESCRIPTIVE_VALIDATION_ONLY',
                grouped_leave_one_source_out=evaluate(loo),
                external_host_holdout=evaluate(external) if external else None,
                external_sources=provenance, target_candidates=targets,
                external_environment={"python": platform.python_version(), "platform": platform.system(),
                                      "machine": platform.machine(), "zlib": zlib.ZLIB_RUNTIME_VERSION,
                                      "packages": {n: importlib.metadata.version(n) for n in ('numpy', 'cryptography', 'brotli', 'lz4')}} if provenance else None,
                target_conclusion='ABSTAIN: no validated MCU-domain classifier',
                limitations=['The v197 corpus is host executable data, not MCU firmware.',
                             'Distinct hashes do not guarantee independent software origins.',
                             'Candidate envelopes are not probabilities; thresholds are fixed sensitivity checks.',
                             'Missing families in holdout are not counted as failed predictions.',
                             'No target format inference from this small corpus.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, default=Path(__file__).with_name('xterra_format_controls_v197.json'))
    parser.add_argument('--holdout', type=Path, action='append', default=[])
    parser.add_argument('-o', '--output', type=Path, required=True)
    args = parser.parse_args()
    source_bytes = args.report.read_bytes()
    result = run(json.loads(source_bytes), args.holdout)
    result['input_report_sha256'] = hashlib.sha256(source_bytes).hexdigest()
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
