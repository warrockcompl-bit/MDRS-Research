#!/usr/bin/env python3
"""Compute model-based PASS probabilities for the three-stratum Recovery Speed design."""
import argparse
import hashlib
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.special import betaincinv
from scipy.stats import binom

from field_preflight import preflight
from field_validation import bound_count, unique_object, validate_plan


@lru_cache(maxsize=32)
def bounds(n, alpha):
    counts = np.arange(n + 1)
    upper = np.ones(n + 1)
    upper[:-1] = betaincinv(counts[:-1] + 1, n - counts[:-1], 1 - alpha)
    return 1 - upper[::-1], upper


def paired_pass(n, alpha, favorable, unfavorable, boundary):
    """Condition on losses, then sum the binomial upper tail of gains."""
    low, high = bounds(n, alpha)
    losses = np.arange(n + 1)
    # First gain count with lower(gains) - upper(losses) >= boundary.
    required = np.searchsorted(low, high + boundary)
    conditional_p = favorable / (1 - unfavorable) if unfavorable < 1 else 0
    return float(binom.pmf(losses, n, unfavorable) @
                 binom.sf(required - 1, n - losses, conditional_p))


def marginal_pass(n, alpha, probability, boundary, direction):
    low, high = bounds(n, alpha)
    if direction == 'max':
        last_pass = np.searchsorted(high, boundary, side='right') - 1
        return float(binom.cdf(last_pass, n, probability))
    first_pass = np.searchsorted(low, boundary)
    return float(binom.sf(first_pass - 1, n, probability))


def probability(value):
    if type(value) not in (int, float) or not 0 <= value <= 1:
        raise ValueError('Scenario probabilities must be numbers in [0, 1]')
    return value


def power(plan_bytes, expected_sha256, scenarios):
    plan, digest, _, improvements = validate_plan(plan_bytes, expected_sha256)
    strata = {s['truth']: s for s in plan['strata']}
    if len(plan['strata']) != 3 or set(improvements) != {
        (strata['nonferrous']['scenario'], 'nonferrous', 'dig_candidate')
    }:
        raise ValueError('Expected one stratum per truth and one target dig improvement')
    alpha = .05 / bound_count(plan['strata'], improvements)
    target = strata['nonferrous']
    n = len(target['trial_ids'])
    results = {}
    if not isinstance(scenarios, dict) or not scenarios:
        raise ValueError('At least one named scenario is required')
    for name, scenario in scenarios.items():
        if not isinstance(scenario, dict) or set(scenario) != {'blank', 'ferrous', 'mixed'}:
            raise ValueError('Expected blank, ferrous and mixed scenario probabilities')
        matrix = scenario['mixed']
        if not isinstance(matrix, list) or len(matrix) != 3 or any(
            not isinstance(row, list) or len(row) != 3 for row in matrix
        ):
            raise ValueError('Mixed response probabilities must be a 3x3 matrix')
        matrix = np.array([[probability(value) for value in row] for row in matrix])
        if not math.isclose(math.fsum(matrix.flat), 1, abs_tol=1e-12, rel_tol=0):
            raise ValueError('Mixed response probabilities must sum to 1')
        matrix /= math.fsum(matrix.flat)
        endpoints = {}
        for truth in ('blank', 'ferrous'):
            control = strata[truth]
            endpoints[truth + '_candidate_false_call'] = marginal_pass(
                len(control['trial_ids']), alpha, probability(scenario[truth]), control['limit'], 'max')
        assumptions = {}
        for start, metric in enumerate(('signal', 'dig_candidate'), 1):
            favorable = float(matrix[:start, start:].sum())
            unfavorable = float(matrix[start:, :start].sum())
            candidate = float(matrix[:, start:].sum())
            assumptions[metric] = {'favorable': favorable, 'unfavorable': unfavorable,
                                   'candidate_rate': candidate, 'difference': favorable - unfavorable}
            endpoints[metric + '_absolute'] = marginal_pass(
                n, alpha, candidate, target['min_' + metric], 'min')
            # The improvement PASS implies dig noninferiority for the same interval.
            boundary = -target['limit'] if metric == 'signal' else next(iter(improvements.values()))
            endpoints[metric + ('_noninferiority' if metric == 'signal' else '_improvement')] = (
                paired_pass(n, alpha, favorable, unfavorable, boundary))
        # Boole's inequality needs no independence between the overlapping target endpoints.
        joint_lower = max(0., 1 - math.fsum(1 - value for value in endpoints.values()))
        results[name] = {'target_assumptions': assumptions, 'endpoint_pass_probabilities': endpoints,
                         'joint_pass_lower': joint_lower, 'joint_pass_upper': min(endpoints.values())}
    return {'plan_sha256': digest, 'pairs': {key: len(s['trial_ids']) for key, s in strata.items()},
            'one_sided_alpha': alpha, 'scenarios': results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    parser.add_argument('scenarios', type=Path)
    parser.add_argument('--sha256', required=True)
    parser.add_argument('-o', type=Path)
    args = parser.parse_args()
    try:
        plan_bytes = args.plan.read_bytes()
        scenario_bytes = args.scenarios.read_bytes()
        scenarios = json.loads(scenario_bytes, object_pairs_hook=unique_object)
        report = power(plan_bytes, args.sha256, scenarios)
        report['scenarios_sha256'] = hashlib.sha256(scenario_bytes).hexdigest()
        report['ideal_preflight'] = preflight(plan_bytes, args.sha256)
        report['evidence'] = 'MODEL_ONLY_NO_PHYSICAL_OBSERVATIONS'
        output = json.dumps(report, indent=2, allow_nan=False) + '\n'
        if args.o:
            with args.o.open('x', encoding='utf-8') as stream:
                stream.write(output)
        else:
            print(output, end='')
    except (OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
