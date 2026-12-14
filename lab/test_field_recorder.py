import csv
import json
import sqlite3
from pathlib import Path
import pytest
from field_recorder import create, digest, read, record, export, interactive
from field_validation import assess


@pytest.fixture
def session(tmp_path):
    p = Path(__file__).with_name('field_plan_example_v120.json').read_bytes()
    path = tmp_path / 'pilot.db'
    create(path, p, digest(p), 186, {'baseline':'Recovery 1','candidate':'Recovery 3','common':'same coil'})
    return path


def test_frozen_plan(session):
    s = read(session)
    assert len(s['rows']) == 120
    assert digest(s['schedule']) == s['schedule_sha']
    assert s['responses'] == []
    with pytest.raises(FileExistsError):
        create(session, s['plan'], s['plan_sha'], 186, s['settings'])


def test_resume_and_partial_export(session):
    record(session, 0, 'none')
    assert read(session)['responses'] == [(0,'none')]
    answers = iter(['x','2','q'])
    messages = []
    folder, report = interactive(session, lambda _:next(answers), messages.append)
    assert any('WZNOWIENIE' in m for m in messages)
    assert report['observations'] == 2 and report['missing_observations'] == 118
    assert report['status'] == 'DESCRIPTIVE_PARTIAL'
    with (folder/'observations.csv').open(newline='') as f:
        assert [x['response'] for x in csv.DictReader(f)] == ['none','nonferrous']
    assert read(session)['responses'] == [(0,'none'),(1,'nonferrous')]
    assert export(session)[0] != folder


def test_full_export_matches_analyzer(session):
    for i in range(120):
        record(session, i, 'mixed')
    folder, report = export(session)
    expected = assess((folder/'plan.json').read_bytes(), (folder/'observations.csv').read_bytes(), digest((folder/'plan.json').read_bytes()), descriptive=True)
    assert {k:v for k,v in report.items() if k != 'pilot_metadata'} == expected
    assert json.loads((folder/'result.json').read_text()) == report
    assert report['observations'] == 120
    with pytest.raises(ValueError):
        record(session, 120, 'none')


def test_reject_stale_and_invalid(session):
    with pytest.raises(ValueError): record(session, 0, 'garbage')
    with pytest.raises(ValueError): record(session, 1, 'none')
    record(session, 0, 'none')
    with pytest.raises(ValueError): record(session, 0, 'mixed')
    assert read(session)['responses'] == [(0,'none')]


def test_tampered_schedule(session):
    with sqlite3.connect(session) as db:
        db.execute('UPDATE pilot SET schedule=?', (b'bad',))
    with pytest.raises(ValueError, match='skrot'): read(session)


def test_gap_rejected(session):
    with sqlite3.connect(session) as db:
        db.execute("INSERT INTO responses VALUES(1,'none')")
    with pytest.raises(ValueError, match='odpowiedzi'): read(session)


def test_missing_session_not_created(tmp_path):
    path = tmp_path/'missing.db'
    with pytest.raises(sqlite3.Error): read(path)
    assert not path.exists()


def test_empty_export(session):
    _, report = export(session)
    assert report['observations'] == 0 and report['status'] == 'DESCRIPTIVE_PARTIAL'


def test_cli_create_resume(tmp_path):
    import subprocess
    import sys
    script = Path(__file__).with_name('field_recorder.py')
    db = tmp_path / 'pilot.db'
    cmd = [sys.executable, '-B', str(script), '--session', str(db)]
    first = subprocess.run(cmd, input='Recovery 1\nRecovery 3\nSame coil\n0\nq\n', text=True, capture_output=True, check=True)
    assert '1/120 obserwacji' in first.stdout
    second = subprocess.run(cmd, input='2\nq\n', text=True, capture_output=True, check=True)
    assert '2/120 obserwacji' in second.stdout
    assert 'WZNOWIENIE' in second.stdout
    assert read(db)['responses'] == [(0,'none'),(1,'nonferrous')]
