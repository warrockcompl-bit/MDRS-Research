"""Bind field qualification to the exact input observations, not only its plan."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest
from field_validation import assess
from test_field_validation import fixture


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def test_same_summary_different_observation_order():
    p, s, h = fixture()
    lines = s.splitlines(keepends=True)
    reordered = lines[0] + ''.join(reversed(lines[1:]))
    a, b = assess(p, s, h), assess(p, reordered, h)
    assert a['observations_sha256'] != b['observations_sha256']
    for r in (a,b):
        del r['observations_sha256']
    assert a == b


@pytest.mark.parametrize('bom,newline', [(False,'\n'),(True,'\n'),(False,'\r\n'),(True,'\r\n')])
def test_exact_bytes(bom,newline):
    p,s,h=fixture()
    raw=(b'\xef\xbb\xbf' if bom else b'')+newline.join(s.splitlines()).encode()+newline.encode()
    r=assess(p,raw,h)
    assert r['observations_sha256']==sha(raw)
    assert r['observations_digest_basis']=='raw_csv_bytes'
    assert r['status']=='PASS'


def test_legacy_text():
    p,s,h=fixture()
    r=assess(p,s,h)
    assert r['observations_sha256']==sha(s.encode('utf-8'))
    assert r['observations_digest_basis']=='utf8_encoded_text'


def test_missing_observation_report_has_digest():
    p,s,h=fixture()
    raw='\n'.join(s.splitlines()[:-1]).encode()
    r=assess(p,raw,h)
    assert r['status']=='INCONCLUSIVE'
    assert r['observations_sha256']==sha(raw)


def test_pinned_digest_matches():
    p,s,h=fixture()
    raw=s.encode()
    assert assess(p,raw,h,expected_observations_sha256=sha(raw).upper())['status']=='PASS'


def test_pinned_digest_rejects_changed_bytes():
    p,s,h=fixture()
    raw=s.encode()
    with pytest.raises(ValueError,match='Observations digest mismatch'):
        assess(p,b'\xef\xbb\xbf'+raw,h,expected_observations_sha256=sha(raw))


def test_cli_raw_digest_and_mismatch(tmp_path):
    p,s,h=fixture()
    raw=b'\xef\xbb\xbf'+s.encode()
    plan=tmp_path/'plan.json'; plan.write_bytes(p)
    obs=tmp_path/'obs.csv'; obs.write_bytes(raw)
    out=tmp_path/'report.json'
    cmd=[sys.executable,str(Path(__file__).with_name('field_validation.py')),str(plan),str(obs),'--sha256',h,'--observations-sha256']
    bad=subprocess.run(cmd+['0'*64,'-o',str(out)],capture_output=True,text=True)
    assert bad.returncode!=0 and 'Observations digest mismatch' in bad.stderr
    assert not out.exists()
    good=subprocess.run(cmd+[sha(raw),'-o',str(out)],capture_output=True,text=True)
    assert good.returncode==0,good.stderr
    assert json.loads(out.read_text())['observations_sha256']==sha(raw)
    assert obs.read_bytes()==raw
