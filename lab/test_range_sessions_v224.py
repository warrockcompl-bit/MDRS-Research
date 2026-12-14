import shutil
import sqlite3

import pytest
from field_recorder import RANGE_PLAN_SHA, RANGE_SETTINGS, create, read, record
from range_sessions import PLAN, PREFIX, inventory, comparison, run


def setup(directory, name=None, seed=220, complete=False):
    p = directory / (name or f'{PREFIX}.sqlite3')
    create(p, PLAN.read_bytes(), RANGE_PLAN_SHA, seed, {**RANGE_SETTINGS, 'common': 'synthetic setup'})
    if complete:
        for i, row in enumerate(read(p)['rows']):
            record(p, i, 'none')
    return p


def fake_runner(path, **kwargs):
    return path


def prompt(*values):
    it = iter(values)
    return lambda _: next(it)


def test_first_run_and_resume(tmp_path):
    p = run(tmp_path, input_fn=prompt('geometry'), print_fn=lambda _: None, runner=fake_runner)
    assert p.exists() and p.name != f'{PREFIX}.sqlite3'
    record(p, 0, 'ferrous')
    assert run(tmp_path, input_fn=prompt(), print_fn=lambda _: None, runner=fake_runner) == p
    assert len(read(p)['responses']) == 1


def test_completed_legacy_new_repeat_preserves_history(tmp_path):
    p = setup(tmp_path, complete=True)
    before = p.read_bytes()
    new = run(tmp_path, input_fn=prompt('n', 'new geometry'), print_fn=lambda _: None, runner=fake_runner)
    assert new != p and new.exists() and p.read_bytes() == before
    assert read(new)['seed'] != read(p)['seed']
    assert len(read(new)['responses']) == 0
    assert len(inventory(tmp_path)) == 2


def test_complete_compare_and_quit_no_new_database(tmp_path):
    p = setup(tmp_path, complete=True)
    messages = []
    assert run(tmp_path, input_fn=prompt('p'), print_fn=messages.append, runner=fake_runner) is None
    assert any('bez laczenia prob' in m and 'Pary kompletne: 20/20' in m for m in messages)
    assert run(tmp_path, input_fn=prompt('q'), print_fn=lambda _: None, runner=fake_runner) is None
    assert [path for path, _ in inventory(tmp_path)] == [p]


def test_multiple_unfinished_needs_selection(tmp_path):
    a = setup(tmp_path)
    b = setup(tmp_path, name=f'{PREFIX}-'+'a'*32+'.sqlite3', seed=221)
    assert run(tmp_path, input_fn=prompt('1'), print_fn=lambda _: None, runner=fake_runner) == sorted([a,b])[0]
    with pytest.raises(ValueError, match='numer'):
        run(tmp_path, input_fn=prompt('3'), print_fn=lambda _: None, runner=fake_runner)


def test_duplicate_flag_without_pooling(tmp_path):
    a = setup(tmp_path, complete=True)
    b = tmp_path / (f'{PREFIX}-'+'b'*32+'.sqlite3')
    shutil.copyfile(a, b)
    text = comparison(inventory(tmp_path))
    assert text.count('Pary kompletne: 20/20') == 2
    assert 'identyczny harmonogram i zapis obserwacji' in text
    assert '40/40' not in text.replace('Zapisane obserwacje: 40/40', '')


def test_corrupt_session_not_silently_discarded(tmp_path):
    (tmp_path / f'{PREFIX}.sqlite3').write_bytes(b'broken')
    with pytest.raises(sqlite3.DatabaseError):
        inventory(tmp_path)


def test_cli_preserves_incomplete_session_and_compares(tmp_path):
    import subprocess
    import sys
    from pathlib import Path
    cmd = [sys.executable, '-B', str(Path(__file__).with_name('range_sessions.py')),
           '--directory', str(tmp_path)]
    first = subprocess.run(cmd, input='fixed geometry\n0\nq\n', text=True,
                           capture_output=True, check=True)
    assert 'Czytelny raport:' in first.stdout
    second = subprocess.run(cmd, input='2\nq\n', text=True, capture_output=True, check=True)
    assert 'WZNOWIENIE W POLOWIE PARY' in second.stdout
    entries = inventory(tmp_path)
    assert len(entries) == 1 and len(entries[0][1]['responses']) == 2
    compared = subprocess.run(cmd + ['--compare'], text=True, capture_output=True, check=True)
    assert 'Pary kompletne: 1/20' in compared.stdout
    assert len(inventory(tmp_path)) == 1
