"""Known exploratory plans cannot be interpreted as confirmation by the recorder."""
import json
from pathlib import Path
import subprocess
import sys

import pytest
from field_recorder import (build_export, create, digest, export, exploratory_plan,
                            read, record, verify_export)

ROOT = Path(__file__).parent
SETTINGS = {'baseline': 'Recovery 2', 'candidate': 'Recovery 3', 'common': 'synthetic control'}


@pytest.mark.parametrize('name', ['field_plan_example_v113.json', 'field_plan_example_v120.json',
                                  'field_plan_recovery_pilot_v187.json', 'field_plan_quick_v205.json'])
def test_known_exploratory_complete_pairs_and_partial(name, tmp_path):
    p = (ROOT/name).read_bytes(); sha = digest(p)
    assert exploratory_plan(sha)
    db = tmp_path/'pilot.sqlite3'
    create(db, p, sha, 205, SETTINGS)
    state = read(db)
    # One complete pair plus one isolated response; neither a missing response
    # nor an unpaired response contributes to the paired denominators.
    record(db, 0, 'nonferrous'); record(db, 1, 'none'); record(db, 2, 'mixed')
    folder, report = export(db)
    assert report['status'] == 'DESCRIPTIVE_PARTIAL'
    assert report['claim'] == 'DESCRIPTIVE_ONLY'
    assert report['pilot_metadata']['assessment_mode'] == 'DESCRIPTIVE_ONLY'
    assert report['observations'] == 3
    assert report['missing_observations'] == len(state['rows']) - 3
    first = state['rows'][0]; other = state['rows'][2]
    for metric in report['strata']:
        match = metric['scenario'] == first['scenario'] and metric['truth'] == first['truth']
        assert metric['n'] == int(match)
        assert 'interval' not in metric and 'status' not in metric
        if match:
            assert metric['only_candidate'] + metric['only_baseline'] == 1
    assert 'one_sided_alpha' not in report
    assert verify_export(folder, sha, expected_seed=205) == report


def test_confirmation_still_uses_original_inference(tmp_path):
    p = (ROOT/'field_plan_recovery_confirmation_v188.json').read_bytes(); sha = digest(p)
    assert not exploratory_plan(sha)
    db = tmp_path/'confirmation.sqlite3'
    create(db, p, sha, 188, SETTINGS)
    state = read(db)
    # A complete synthetic 1600-pair example exercises the unchanged decision
    # without 3200 separate SQLite commits (the recorder is tested separately).
    state['responses'] = [(i, 'nonferrous' if r['truth'] == 'nonferrous' and
                           r['configuration'] == state['parsed']['candidate'] else 'none')
                          for i, r in enumerate(state['rows'])]
    _, report = build_export(state)
    assert report['status'] == 'PASS'
    assert report['claim'] == 'PREDECLARED_IMPROVEMENT_WITH_SAFEGUARDS'
    assert 'assessment_mode' not in report['pilot_metadata']


def test_historical_export_verifies_and_cli_warns(tmp_path):
    p = (ROOT/'field_plan_quick_v205.json').read_bytes(); sha = digest(p)
    db = tmp_path/'quick.sqlite3'; create(db,p,sha,205,SETTINGS)
    record(db,0,'none'); record(db,1,'mixed')
    folder, new = export(db)
    observations, legacy = build_export(read(db), legacy_inference=True)
    assert legacy['status'] == 'INCONCLUSIVE' and 'assessment_mode' not in legacy['pilot_metadata']
    assert observations == (folder/'observations.csv').read_bytes()
    (folder/'result.json').write_text(json.dumps(legacy),encoding='utf-8')
    assert verify_export(folder,sha) == legacy
    proc = subprocess.run([sys.executable,'-B',str(ROOT/'field_recorder.py'),'--verify-export',str(folder),
                           '--sha256',sha],capture_output=True,text=True,check=True)
    assert 'historyczny raport' in proc.stdout
    _, new_again = export(db)
    assert new_again == new


def test_wrong_mode_rejected(tmp_path):
    p = (ROOT/'field_plan_quick_v205.json').read_bytes(); sha = digest(p)
    db = tmp_path/'quick.sqlite3'; create(db,p,sha,205,SETTINGS)
    folder, report = export(db)
    report['pilot_metadata']['assessment_mode'] = 'CONFIRMED'
    (folder/'result.json').write_text(json.dumps(report),encoding='utf-8')
    with pytest.raises(ValueError): verify_export(folder,sha)


@pytest.mark.parametrize('name', ['field_plan_example_v113.json','field_plan_example_v120.json',
                                  'field_plan_recovery_pilot_v187.json','field_plan_quick_v205.json'])
def test_standalone_cli_uses_same_pilot_semantics(name,tmp_path):
    p = (ROOT/name).read_bytes(); sha = digest(p)
    db = tmp_path/'pilot.sqlite3'; create(db,p,sha,205,SETTINGS)
    record(db,0,'none'); record(db,1,'mixed')
    folder, report = export(db)
    result = subprocess.run([sys.executable,'-B',str(ROOT/'field_validation.py'),str(folder/'plan.json'),
                           str(folder/'observations.csv'),'--sha256',sha],capture_output=True,text=True,check=True)
    assert json.loads(result.stdout) == {k:v for k,v in report.items() if k != 'pilot_metadata'}
