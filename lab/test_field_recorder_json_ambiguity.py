"""Evidence must have a unique JSON interpretation; no device I/O."""
import json
from pathlib import Path
import sqlite3

import pytest
from field_recorder import create, digest, export, read, record, verify_export

PLAN = Path(__file__).with_name('field_plan_quick_v205.json').read_bytes()
SHA = digest(PLAN)


@pytest.fixture
def session(tmp_path):
    db = tmp_path / 'pilot.sqlite3'
    create(db, PLAN, SHA, 205, {'baseline':'RS2', 'candidate':'RS3', 'common':'synthetic'})
    record(db, 0, 'none')
    return db


@pytest.mark.parametrize('bad', [
    '{"baseline":"RS9","baseline":"RS2","candidate":"RS3","common":"synthetic"}',
    '{"baseline":"RS2","candidate":"RS3","common":"synthetic","x":NaN}',
    '{"baseline":"RS2","candidate":"RS3","common":"synthetic","x":Infinity}',
])
def test_ambiguous_stored_settings_rejected(session, bad):
    with sqlite3.connect(session) as db:
        db.execute('UPDATE pilot SET settings=?', (bad,))
    before = session.read_bytes()
    with pytest.raises(ValueError, match='ustawienia sesji'):
        read(session)
    with pytest.raises(ValueError, match='ustawienia sesji'):
        record(session, 1, 'none')
    assert session.read_bytes() == before


@pytest.mark.parametrize('kind', ['root_duplicate', 'nested_duplicate', 'same_value',
                                 'nonfinite', 'not_object', 'not_metadata'])
def test_ambiguous_export_rejected(session, kind):
    folder, report = export(session)
    path = folder / 'result.json'
    assert verify_export(folder, SHA) == report
    raw = json.dumps(report)
    if kind == 'root_duplicate':
        raw = raw.replace('{', '{"status":"PASS",', 1)
    elif kind == 'nested_duplicate':
        raw = raw.replace('"settings": {', '"settings": {"baseline":"RS9",', 1)
    elif kind == 'same_value':
        raw = raw.replace('{', '{"status":"DESCRIPTIVE_PARTIAL",', 1)
    elif kind == 'nonfinite':
        raw = raw.replace('{', '{"ignored":NaN,', 1)
    elif kind == 'not_object':
        raw = '[]'
    elif kind == 'not_metadata':
        report['pilot_metadata'] = []
        raw = json.dumps(report)
    path.write_text(raw, encoding='utf-8')
    with pytest.raises(ValueError):
        verify_export(folder, SHA)
