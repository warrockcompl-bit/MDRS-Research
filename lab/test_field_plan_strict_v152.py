"""Fail closed when a frozen qualification plan contains ignored criteria."""
import json
from pathlib import Path
import pytest
from field_validation import assess
from field_preflight import preflight
from test_field_improvement_v120 import updated, encode


def reject_both(plan, csv):
    raw, csv, digest = encode(plan, csv)
    with pytest.raises(ValueError, match='plan field|stratum field|Nonfinite'):
        preflight(raw, digest)
    with pytest.raises(ValueError, match='plan field|stratum field|Nonfinite'):
        assess(raw, csv, digest)


def test_misspelled_second_improvement_cannot_pass():
    raw, csv, _ = updated(baseline='mixed')
    plan = json.loads(raw)
    plan['strata'][2]['improvment'] = {'signal': .05}
    # Blank improvement is real in this fixture; coin signal is unchanged.
    reject_both(plan, csv)


@pytest.mark.parametrize('key,value', [
    ('improvement', {'signal': .05}), ('confidence', .99), ('minimum_pairs', 1000),
    ('metadata', {'unverified': True}), ('typo', float('nan')),
])
def test_unknown_top_level_fields(key, value):
    raw, csv, _ = updated(baseline='mixed')
    plan = json.loads(raw)
    plan[key] = value
    reject_both(plan, csv)


@pytest.mark.parametrize('index,key,value', [
    (0, 'min_signal', .95), (1, 'min_dig_candidate', .95),
    (2, 'max_false_signal', .01), (2, 'min_dig_candiate', .99),
    (0, 'notes', 'not an evaluated criterion'),
])
def test_wrong_scope_or_unknown_stratum_fields(index, key, value):
    raw, csv, _ = updated(baseline='mixed')
    plan = json.loads(raw)
    plan['strata'][index][key] = value
    reject_both(plan, csv)


def test_correctly_spelled_second_improvement_is_evaluated():
    raw, csv, _ = updated(baseline='mixed')
    plan = json.loads(raw)
    plan['strata'][2]['improvement'] = {'signal': .05}
    raw, csv, digest = encode(plan, csv)
    actual = assess(raw, csv, digest)
    assert actual['status'] != 'PASS'
    assert actual['confidence_bound_count'] == preflight(raw, digest)['confidence_bound_count'] == 24


def test_historical_example_preflight_unchanged():
    import hashlib
    base = Path(__file__).parent
    raw = (base/'field_plan_example_v120.json').read_bytes()
    assert preflight(raw, hashlib.sha256(raw).hexdigest()) == json.loads((base/'field_preflight_example_v121.json').read_text())
