"""Verify the short exploratory plan on the existing recorder; no physical data."""
from collections import Counter
from pathlib import Path
from field_recorder import create, digest, read, record, export
from field_validation import validate_plan

PLAN = Path(__file__).with_name('field_plan_quick_v205.json')


def test_quick_schedule_balance_and_isolation(tmp_path):
    p = PLAN.read_bytes()
    plan, _, expected, _ = validate_plan(p, digest(p))
    assert len(expected) == 12
    db = tmp_path / 'quick.sqlite3'
    create(db, p, digest(p), 205, {'baseline':'Recovery 2', 'candidate':'Recovery 3', 'common':'Park 1, same conditions'})
    rows = read(db)['rows']
    assert len(rows) == 24
    for s in plan['strata']:
        first = Counter(r['configuration'] for r in rows[::2] if r['scenario'] == s['scenario'])
        assert first == {plan['baseline']:2, plan['candidate']:2}
    record(db, 0, 'none')
    assert read(db)['responses'] == [(0,'none')]
    _, report = export(db)
    assert report['observations'] == 1 and report['status'] == 'DESCRIPTIVE_PARTIAL'


def test_perfect_synthetic_quick_pilot_is_not_evidence_of_improvement(tmp_path):
    p = PLAN.read_bytes(); db = tmp_path / 'quick.sqlite3'
    create(db, p, digest(p), 205, {'baseline':'Recovery 2', 'candidate':'Recovery 3', 'common':'synthetic control'})
    state = read(db)
    for i, row in enumerate(state['rows']):
        if row['truth'] == 'blank': response = 'none'
        elif row['truth'] == 'ferrous': response = 'ferrous'
        else: response = 'nonferrous' if row['configuration'] == state['parsed']['candidate'] else 'none'
        record(db, i, response)
    _, report = export(db)
    assert report['observations'] == 24
    assert report['planned_pairs'] == 12
    assert report['status'] == 'DESCRIPTIVE_COMPLETE'
    assert report['claim'] == 'DESCRIPTIVE_ONLY'
    assert report['pilot_metadata']['physical_measurements_verified'] is False
