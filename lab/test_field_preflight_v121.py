import copy
import csv
import hashlib
import io
import json
from pathlib import Path

import pytest
from field_preflight import preflight, minimum_pairs
from field_validation import assess

EXAMPLE = json.loads(Path(__file__).with_name('field_plan_example_v120.json').read_text())


def encoded(plan):
    raw = json.dumps(plan).encode()
    return raw, hashlib.sha256(raw).hexdigest()


def run(plan):
    return preflight(*encoded(plan))


def with_counts(counts):
    plan = copy.deepcopy(EXAMPLE)
    for stratum, count in zip(plan['strata'], counts):
        stratum['trial_ids'] = [f'trial-{i}' for i in range(count)]
    return plan


def perfect_observations(plan, tied=False):
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(['scenario', 'trial_id', 'configuration', 'truth', 'response'])
    for s in plan['strata']:
        good = 'nonferrous' if s['truth'] == 'nonferrous' else 'none'
        bad = 'none' if s['truth'] == 'nonferrous' else 'nonferrous'
        for t in s['trial_ids']:
            writer.writerow([s['scenario'], t, plan['baseline'], s['truth'], good if tied else bad])
            writer.writerow([s['scenario'], t, plan['candidate'], s['truth'], good])
    return stream.getvalue()


def actual(plan, tied=False):
    raw, digest = encoded(plan)
    return assess(raw, perfect_observations(plan, tied), digest)


def test_example_impossible():
    result = run(EXAMPLE)
    assert result['status'] == 'IMPOSSIBLE_AT_PLANNED_N'
    assert result['planned_pairs'] == 60
    assert result['minimum_total_pairs_ideal'] == 291
    assert [s['minimum_pairs_ideal'] for s in result['strata']] == [117, 117, 57]
    assert result['confidence_bound_count'] == 20


def test_exact_minimum_reaches_pass():
    plan = with_counts([117, 117, 57])
    assert run(plan)['status'] == 'POSSIBLE_IN_IDEAL_CASE'
    assert actual(plan)['status'] == 'PASS'


@pytest.mark.parametrize('counts', [[116,117,57], [117,116,57], [117,117,56]])
def test_one_less_pair_fails_qualification(counts):
    plan = with_counts(counts)
    assert run(plan)['status'] == 'IMPOSSIBLE_AT_PLANNED_N'
    assert actual(plan)['status'] == 'INCONCLUSIVE'


@pytest.mark.parametrize('counts', [[1,1,1], [20,20,20], [200,200,200]])
def test_ideal_bounds_match_actual_validator(counts):
    plan = with_counts(counts)
    result, measured = run(plan), actual(plan)
    actual_by_key = {(r['scenario'],r['metric']): r for r in measured['strata']}
    for s in result['strata']:
        for e in s['endpoints']:
            r = actual_by_key[s['scenario'], e['metric']]
            side = 1 if e['direction'] == 'max' else 0
            assert e['optimistic_bound'] == r['interval'][side]
            assert e['possible_at_planned_n'] == (r['status'] == 'PASS')


def test_tied_is_not_improvement():
    plan = with_counts([117,117,117])
    r = run(plan)
    endpoints = {e['metric']:e for e in r['strata'][2]['endpoints']}
    assert endpoints['signal']['minimum_pairs_if_no_discordance'] == 117
    assert endpoints['dig_candidate_improvement']['minimum_pairs_if_no_discordance'] is None
    assert actual(plan, tied=True)['status'] != 'PASS'


@pytest.mark.parametrize('stratum,key,value', [(0,'limit',0),(2,'min_signal',1),(0,'limit',1e-9)])
def test_unattainable_within_existing_plan_limit(stratum,key,value):
    plan = copy.deepcopy(EXAMPLE)
    plan['strata'][stratum][key] = value
    assert run(plan)['minimum_total_pairs_ideal'] is None


def test_schema1_supported():
    plan = copy.deepcopy(EXAMPLE)
    plan['schema'] = 1
    del plan['strata'][2]['improvement']
    assert run(plan)['confidence_bound_count'] == 16


def test_invalid_digest():
    raw, _ = encoded(EXAMPLE)
    with pytest.raises(ValueError, match='digest'):
        preflight(raw, '0'*64)


def test_invalid_plan_not_accepted():
    plan = copy.deepcopy(EXAMPLE)
    plan['strata'][0]['trial_ids'].append(plan['strata'][0]['trial_ids'][0])
    with pytest.raises(ValueError, match='placement'):
        run(plan)


def test_minimum_binary_search():
    assert minimum_pairs(lambda n: n >= 1) == 1
    assert minimum_pairs(lambda n: n >= 10000) == 10000
    assert minimum_pairs(lambda n: n >= 10001) is None
