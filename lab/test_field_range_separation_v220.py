"""Synthetic controls for the new exploratory range/separation pilot."""
from collections import Counter
from pathlib import Path
import json
import subprocess
import sys

import pytest
from field_recorder import build_export, create, digest, export, read, record, verify_export
from field_validation import exploratory_plan, historical_exploratory_plan, validate_plan

ROOT = Path(__file__).parent
PLAN = ROOT/'field_plan_range_separation_v220.json'
SETTINGS = {'baseline': 'Recovery 2', 'candidate': 'Recovery 3', 'common': 'synthetic control'}


def new_session(tmp_path):
    p = PLAN.read_bytes()
    sha = digest(p)
    db = tmp_path/'range-separation.sqlite3'
    create(db, p, sha, 220, SETTINGS)
    return db, sha


def test_five_conditions_balanced_and_digest_pinned(tmp_path):
    db, sha = new_session(tmp_path)
    p, _, trials, _ = validate_plan(PLAN.read_bytes(), sha)
    assert exploratory_plan(sha) and not historical_exploratory_plan(sha)
    assert len(trials) == 20 and len(p['strata']) == 5
    assert {s['scenario'] for s in p['strata']} == {'blank_control', 'iron_only', 'coin_alone_near_limit', 'coin_near_iron_wider_gap', 'coin_near_iron_tighter_gap'}
    rows = read(db)['rows']
    assert len(rows) == 40
    for s in p['strata']:
        counts = Counter(r['configuration'] for r in rows[::2] if r['scenario'] == s['scenario'])
        assert counts == {p['baseline']: 2, p['candidate']: 2}
    launcher = (ROOT/'START_XTERRA_RANGE_SEPARATION_PILOT.cmd').read_text()
    from range_sessions import PLAN as repeat_plan, RANGE_PLAN_SHA, PREFIX
    assert 'range_sessions.py' in launcher
    assert RANGE_PLAN_SHA == sha and repeat_plan.read_bytes() == PLAN.read_bytes()
    assert PREFIX + '.sqlite3' == 'pilot-range-separation-v220.sqlite3'


def test_distinguishes_range_loss_from_separation_gain(tmp_path):
    db, sha = new_session(tmp_path)
    state = read(db)
    for i, row in enumerate(state['rows']):
        is_b = row['configuration'] == state['parsed']['candidate']
        if row['truth'] == 'blank': response = 'none'
        elif row['truth'] == 'ferrous': response = 'ferrous'
        elif row['scenario'] == 'coin_alone_near_limit': response = 'none' if is_b else 'nonferrous'
        else: response = 'nonferrous' if is_b else 'ferrous'
        record(db, i, response)
    folder, report = export(db)
    assert report['status'] == 'DESCRIPTIVE_COMPLETE'
    assert report['claim'] == 'DESCRIPTIVE_ONLY'
    assert report['planned_pairs'] == 20 and report['observations'] == 40
    metrics = {(x['scenario'], x['metric']):x for x in report['strata']}
    assert metrics['coin_alone_near_limit', 'signal']['estimate'] == -1
    assert metrics['coin_alone_near_limit', 'dig_candidate']['estimate'] == -1
    for scenario in ('coin_near_iron_wider_gap', 'coin_near_iron_tighter_gap'):
        assert metrics[scenario, 'dig_candidate']['estimate'] == 1
        assert metrics[scenario, 'signal']['estimate'] == 0
    assert all(x['n'] == 4 and 'interval' not in x and 'status' not in x for x in metrics.values())
    assert verify_export(folder, sha, expected_seed=220) == report
    proc = subprocess.run([sys.executable,'-B',str(ROOT/'field_validation.py'),str(folder/'plan.json'),str(folder/'observations.csv'),'--sha256',sha],capture_output=True,text=True,check=True)
    assert json.loads(proc.stdout) == {k:v for k,v in report.items() if k != 'pilot_metadata'}


def test_partial_resume_and_no_historical_downgrade(tmp_path):
    db, sha = new_session(tmp_path)
    record(db, 0, 'none'); record(db, 1, 'mixed'); record(db, 2, 'ferrous')
    folder, report = export(db)
    assert report['status'] == 'DESCRIPTIVE_PARTIAL'
    assert report['missing_observations'] == 37
    first = read(db)['rows'][0]
    for row in report['strata']:
        assert row['n'] == int(row['scenario'] == first['scenario'])
    assert verify_export(folder, sha) == report
    # A new plan has no legitimate historical inferential report.
    observations, legacy = build_export(read(db), legacy_inference=True)
    assert observations == (folder/'observations.csv').read_bytes()
    assert 'assessment_mode' not in legacy['pilot_metadata']
    (folder/'result.json').write_text(json.dumps(legacy), encoding='utf-8')
    with pytest.raises(ValueError): verify_export(folder, sha)
    record(db, 3, 'none')
    _, resumed = export(db)
    assert resumed['observations'] == 4


def test_interactive_correct_geometry_and_pair_instructions(tmp_path):
    from field_recorder import interactive, RANGE_SETUP, RANGE_PLAN_SHA
    db, sha = new_session(tmp_path)
    assert sha == RANGE_PLAN_SHA
    messages = []
    _, report = interactive(db, input_fn=lambda _: '0', print_fn=messages.append)
    assert report['observations'] == 40
    trial_lines = [m for m in messages if m.startswith('Proba ')]
    for line, row in zip(trial_lines, read(db)['rows'], strict=True):
        assert RANGE_SETUP[row['scenario']] in line
    isolated = [m for m in trial_lines if 'coin_alone_near_limit' in m]
    assert len(isolated) == 8
    assert all('sama moneta, bez zelaza' in m and 'moneta obok zelaza' not in m for m in isolated)
    assert messages.count('Przygotuj nowe ulozenie wg warunku.') == 20
    assert messages.count('Zachowaj dokladnie to samo ulozenie z pierwszej proby pary.') == 20


def test_interactive_midpair_resume_keeps_geometry(tmp_path):
    from field_recorder import interactive
    db, _ = new_session(tmp_path)
    record(db, 0, 'none')
    messages = []
    _, report = interactive(db, input_fn=lambda _: 'q', print_fn=messages.append)
    assert report['observations'] == 1
    assert any('WZNOWIENIE W POLOWIE PARY' in m for m in messages)
    assert 'Zachowaj dokladnie to samo ulozenie z pierwszej proby pary.' in messages
    assert 'Przygotuj nowe ulozenie wg warunku.' not in messages
