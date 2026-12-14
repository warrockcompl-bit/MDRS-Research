"""Verify practical pilot defaults and the derived report without hardware."""
import subprocess
import sys
from pathlib import Path

import pytest
from field_recorder import (RANGE_PLAN_SHA, RANGE_SETTINGS, create, export,
                            read, record, verify_export)

ROOT = Path(__file__).parent
PLAN = ROOT / 'field_plan_range_separation_v220.json'


def session(tmp_path, settings=None):
    db = tmp_path / 'pilot.db'
    create(db, PLAN.read_bytes(), RANGE_PLAN_SHA, 220,
           {**RANGE_SETTINGS, 'common': 'synthetic geometry', **(settings or {})})
    return db


def test_cli_new_range_plan_fixes_ab(tmp_path):
    db = tmp_path / 'pilot.db'
    cmd = [sys.executable, '-B', str(ROOT/'field_recorder.py'), '--session', str(db),
           '--plan', str(PLAN), '--sha256', RANGE_PLAN_SHA, '--seed', '220']
    first = subprocess.run(cmd, input='fixed geometry\n0\nq\n', text=True,
                           capture_output=True, check=True)
    assert 'A = Recovery 2, B = Recovery 3' in first.stdout
    assert 'A - ustawienie' not in first.stdout and 'B - ustawienie' not in first.stdout
    assert 'summary.txt' in first.stdout
    assert read(db)['settings'] == {**RANGE_SETTINGS, 'common': 'fixed geometry'}
    second = subprocess.run(cmd, input='2\nq\n', text=True, capture_output=True, check=True)
    assert 'WZNOWIENIE' in second.stdout
    assert len(read(db)['responses']) == 2


def test_summary_reports_range_loss_and_separation_gain_independently(tmp_path):
    db = session(tmp_path)
    state = read(db)
    for i, row in enumerate(state['rows']):
        candidate = row['configuration'] == state['parsed']['candidate']
        scenario = row['scenario']
        response = ('none' if row['truth'] == 'blank' else 'ferrous' if row['truth'] == 'ferrous'
                    else ('none' if candidate else 'nonferrous') if scenario == 'coin_alone_near_limit'
                    else ('nonferrous' if candidate else 'ferrous'))
        record(db, i, response)
    folder, report = export(db)
    text = (folder/'summary.txt').read_text(encoding='utf-8')
    assert 'Pary kompletne: 20/20' in text
    assert 'sama moneta, bez zelaza; ustalona odleglosc graniczna / dowolny sygnal | 4/4 | 0/4 | -4 | 4 | 0' in text
    assert 'ustalony mniejszy odstep / sygnal kolorowy/mieszany | 0/4 | 4/4 | +4 | 0 | 4' in text
    assert 'ustalony wiekszy odstep / sygnal kolorowy/mieszany | 0/4 | 4/4 | +4 | 0 | 4' in text
    assert 'bez kwalifikacji poprawy' in text
    assert verify_export(folder, RANGE_PLAN_SHA) == report
    assert (export(db)[0]/'summary.txt').read_bytes() == (folder/'summary.txt').read_bytes()


def test_partial_no_pair_is_not_zero_result(tmp_path):
    db = session(tmp_path)
    record(db, 0, 'nonferrous')
    folder, report = export(db)
    text = (folder/'summary.txt').read_text(encoding='utf-8')
    assert 'Pary kompletne: 0/20' in text and 'Jedna niepelna para' in text
    assert text.count('brak par | brak par') == 8
    assert report['observations'] == 1
    assert verify_export(folder, RANGE_PLAN_SHA) == report


def test_historical_and_tampered_summary(tmp_path):
    db = session(tmp_path)
    folder, report = export(db)
    summary = folder/'summary.txt'
    summary.write_text('fictional improvement', encoding='utf-8')
    with pytest.raises(ValueError, match='podsumowanie'):
        verify_export(folder, RANGE_PLAN_SHA)
    summary.unlink()  # historical exports did not have this optional derived file
    assert verify_export(folder, RANGE_PLAN_SHA) == report


def test_old_custom_settings_warn_without_mutating(tmp_path):
    from field_recorder import interactive
    db = session(tmp_path, {'baseline': 'Recovery 1'})
    messages = []
    folder, report = interactive(db, input_fn=lambda _: 'q', print_fn=messages.append)
    assert any('UWAGA: zapisane etykiety A/B' in m for m in messages)
    assert 'UWAGA: zapisane etykiety A/B' in (folder/'summary.txt').read_text(encoding='utf-8')
    assert read(db)['settings']['baseline'] == 'Recovery 1'
    assert verify_export(folder, RANGE_PLAN_SHA) == report
