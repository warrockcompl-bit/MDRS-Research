#!/usr/bin/env python3
"""Check whether a fixed field plan can pass even with ideal observations.
No observations required; not a statistical power calculation.
"""
import argparse
import json
from pathlib import Path
from field_validation import validate_plan, bound_count, upper, lower

MAX_PAIRS = 10000  # Existing per-stratum validator limit.


def minimum_pairs(predicate):
    """First permitted positive n satisfying a monotone optimistic bound."""
    if not predicate(MAX_PAIRS):
        return None
    lo, hi = 1, MAX_PAIRS
    while lo < hi:
        mid = (lo + hi) // 2
        if predicate(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo


def preflight(plan_bytes, expected_sha256):
    p, digest, _, improvements = validate_plan(plan_bytes, expected_sha256)
    count = bound_count(p['strata'], improvements)
    alpha = .05 / count
    strata = []
    for s in p['strata']:
        n = len(s['trial_ids'])
        scenario, truth = s['scenario'], s['truth']
        endpoints = []

        def endpoint(metric, direction, boundary, ideal, *, tied=None):
            def passes(value):
                return value <= boundary if direction == 'max' else value >= boundary
            row = {'metric': metric, 'direction': direction, 'boundary': boundary,
                   'optimistic_bound': ideal(n),
                   'minimum_pairs_ideal': minimum_pairs(lambda m: passes(ideal(m))),
                   'possible_at_planned_n': passes(ideal(n))}
            if tied is not None:
                row['bound_if_no_discordance'] = tied(n)
                row['minimum_pairs_if_no_discordance'] = minimum_pairs(lambda m: passes(tied(m)))
            endpoints.append(row)

        # Candidate makes no false calls; paired improvement assumes all
        # baseline calls are false. For targets candidate hits all, baseline none.
        def perfect_difference(m):
            return max(-1.0, lower(m, m, alpha) - upper(0, m, alpha))

        def tied_difference(m):
            return -upper(0, m, alpha)

        metrics = ('signal', 'dig_candidate') if truth == 'nonferrous' else (
            'signal' if truth == 'blank' else 'dig_candidate',)
        for metric in metrics:
            if truth == 'nonferrous':
                endpoint(metric, 'min', -s['limit'], perfect_difference, tied=tied_difference)
                endpoint(metric + '_absolute', 'min', s['min_' + metric],
                         lambda m: lower(m, m, alpha))
            else:
                endpoint(metric, 'max', s['limit'], lambda m: upper(0, m, alpha))
            margin = improvements.get((scenario, truth, metric))
            if margin is not None:
                endpoint(metric + '_improvement', 'min', margin, perfect_difference,
                         tied=tied_difference)
        minima = [x['minimum_pairs_ideal'] for x in endpoints]
        strata.append({'scenario': scenario, 'truth': truth, 'planned_pairs': n,
                       'minimum_pairs_ideal': max(minima) if None not in minima else None,
                       'possible_at_planned_n': all(x['possible_at_planned_n'] for x in endpoints),
                       'endpoints': endpoints})
    mins = [s['minimum_pairs_ideal'] for s in strata]
    return {'plan_sha256': digest, 'confidence_bound_count': count, 'one_sided_alpha': alpha,
            'status': 'POSSIBLE_IN_IDEAL_CASE' if all(s['possible_at_planned_n'] for s in strata)
                      else 'IMPOSSIBLE_AT_PLANNED_N',
            'planned_pairs': sum(s['planned_pairs'] for s in strata),
            'minimum_total_pairs_ideal': sum(mins) if None not in mins else None,
            'strata': strata,
            'limitations': 'Optimistic lower limit only, not a power or sample-size recommendation. '
                           'Null means unattainable within the permitted 10000 pairs per stratum. '
                           'Assumes same endpoints and confidence allocation, independent paired '
                           'placements; no physical observations, no evidence of improvement.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    parser.add_argument('--sha256', required=True)
    parser.add_argument('-o', type=Path)
    args = parser.parse_args()
    try:
        result = preflight(args.plan.read_bytes(), args.sha256)
        out = json.dumps(result, indent=2, allow_nan=False) + '\n'
        if args.o:
            with args.o.open('x', encoding='utf-8') as stream:
                stream.write(out)
        else:
            print(out, end='')
    except (ValueError, TypeError, KeyError, OSError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
