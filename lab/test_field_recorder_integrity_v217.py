"""Regression: explicit session identity and reproducible export, no detector."""
import csv
import io
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from field_recorder import create, digest, export, read, record, verify_export
from field_schedule import schedule
from field_validation import assess

ROOT = Path(__file__).resolve().parent
PLAN = ROOT / 'field_plan_quick_v205.json'
OTHER = ROOT / 'field_plan_recovery_pilot_v187.json'
SEED = 205


@pytest.fixture
def session(tmp_path):
    p = PLAN.read_bytes()
    db = tmp_path / 'pilot.sqlite3'
    create(db, p, digest(p), SEED, {'baseline':'Recovery 2', 'candidate':'Recovery 3', 'common':'synthetic'})
    record(db, 0, 'none')
    return db


def cli(*args):
    return subprocess.run([sys.executable, '-B', str(ROOT/'field_recorder.py'), *map(str,args)],
                          input='2\nq\n', text=True, capture_output=True, timeout=20)


@pytest.mark.parametrize('bad_args', [('--plan', OTHER), ('--sha256', '0'*64), ('--seed', 206)])
@pytest.mark.parametrize('export_only', [False, True])
def test_resume_rejects_mismatched_explicit_identity(session, bad_args, export_only):
    prior = session.read_bytes()
    proc = cli('--session', session, *bad_args, *(['--export-only'] if export_only else []))
    assert proc.returncode != 0 and 'rozni sie' in proc.stderr
    assert session.read_bytes() == prior
    assert not list(session.parent.glob('pilot-export-*'))
    assert read(session)['responses'] == [(0,'none')]


def test_matching_explicit_identity_and_legacy_resume(session):
    assert cli('--session',session,'--plan',PLAN,'--sha256',digest(PLAN.read_bytes()).upper(),'--seed',SEED).returncode == 0
    assert cli('--session',session).returncode == 0
    assert len(read(session)['responses']) == 3


def test_wrong_schedule_with_valid_checksum(session):
    raw = PLAN.read_bytes(); other = schedule(raw,digest(raw),SEED+1)
    with sqlite3.connect(session) as db:
        db.execute('UPDATE pilot SET schedule=?,schedule_sha=?',(other,digest(other)))
    with pytest.raises(ValueError,match='seed'): read(session)


def test_wrong_seed_without_schedule_change(session):
    with sqlite3.connect(session) as db: db.execute('UPDATE pilot SET seed=?',(str(SEED+1),))
    with pytest.raises(ValueError,match='seed'): read(session)


def test_noninteger_seed_does_not_create_file(tmp_path):
    p=PLAN.read_bytes(); dest=tmp_path/'bad.sqlite3'
    with pytest.raises(ValueError,match='Seed'): create(dest,p,digest(p),True,{'baseline':'A','candidate':'B','common':'C'})
    assert not dest.exists()


def test_portable_export_partial_and_full(session):
    expected=digest(PLAN.read_bytes())
    folder,report=export(session)
    assert verify_export(folder,expected,expected_seed=SEED)==report
    for i in range(1,24): record(session,i,'mixed')
    folder,report=export(session)
    assert verify_export(folder,expected)==report
    assert cli('--verify-export',folder,'--sha256',expected,'--seed',SEED).returncode==0
    assert cli('--verify-export',folder).returncode!=0
    assert cli('--verify-export',folder,'--sha256',expected,'--plan',OTHER).returncode!=0
    assert cli('--verify-export',folder,'--sha256',expected,'--seed',SEED+1).returncode!=0
    with pytest.raises(ValueError): verify_export(folder,'0'*64)


@pytest.mark.parametrize('tamper',['schedule','report','nonprefix','observation','settings','physical_flag'])
def test_export_detects_inconsistent_evidence(session,tamper):
    record(session,1,'mixed')
    folder,report=export(session)
    expected=digest(PLAN.read_bytes())
    if tamper=='schedule':
        (folder/'schedule.csv').write_bytes(schedule(PLAN.read_bytes(),expected,SEED+1))
    elif tamper=='report':
        report['observations']=99
        (folder/'result.json').write_text(json.dumps(report),encoding='utf-8')
    elif tamper in ('nonprefix','observation'):
        path=folder/'observations.csv'; data=list(csv.reader(io.StringIO(path.read_text(encoding='utf-8'))))
        if tamper=='nonprefix': data[1],data[2]=data[2],data[1]
        else: data[1][-1]='ferrous'
        stream=io.StringIO(newline='');csv.writer(stream).writerows(data); raw=stream.getvalue().encode();path.write_bytes(raw)
        if tamper=='nonprefix':
            # Even a recomputed analyzer report cannot make an out-of-order export valid.
            updated=assess(PLAN.read_bytes(),raw,expected);updated['pilot_metadata']=report['pilot_metadata']
            (folder/'result.json').write_text(json.dumps(updated),encoding='utf-8')
    else:
        if tamper=='settings': report['pilot_metadata']['settings']['candidate']='Recovery 2'
        else: report['pilot_metadata']['physical_measurements_verified']=0
        (folder/'result.json').write_text(json.dumps(report),encoding='utf-8')
    with pytest.raises(ValueError): verify_export(folder,expected)
