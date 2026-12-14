import hashlib
import json
from pathlib import Path
import subprocess
import pytest
import xterra_usb_capture_review as m
from test_xterra_usb_capture_review import check, desc, row
from test_xterra_inventory_review_v154 import fixture


def test_match_is_not_authorization():
    r = m.correlate_inventory(fixture(), check(desc(), row(2)))
    assert r['status'] == 'PID_SCOPE_MATCH'
    assert r['candidate_scope'] == dict(section=1, interface=0, bus=2, address=7)
    for key in ('physical_identity_verified','continuous_session_verified','native_link_verified','payload_export_authorized'):
        assert r[key] is False


@pytest.mark.parametrize('capture,status', [
    (check(row()), 'CAPTURE_NO_DESCRIPTOR'),
    (check(row(vid='0x1c6e',pid='0x1321')), 'PID_MISMATCH'),
    (check(desc(),desc(2,bus='3')), 'AMBIGUOUS_SCOPE'),
    (check(desc(),row(2,vid='0x1c6e',pid='0x1321',bus='3')), 'AMBIGUOUS_SCOPE'),
    (check(desc(),row(2,vid='0x1234',pid='0x1234')), 'SCOPE_INCOMPLETE_OR_TRUNCATED'),
    (check(desc(),row(2,cap='90')), 'SCOPE_INCOMPLETE_OR_TRUNCATED'),
    (check(desc(sec='')), 'SCOPE_INCOMPLETE_OR_TRUNCATED'),
])
def test_inconclusive_capture(capture,status):
    result = m.correlate_inventory(fixture(),capture)
    assert result['status'] == status
    assert result['candidate_scope'] is None


def test_inconclusive_inventory():
    r = fixture()
    r.update(status='INCONCLUSIVE', assessment='MINELAB_TRANSIENT_OR_AMBIGUOUS')
    r['candidates'][0]['disappeared_after_disconnect'] = False
    assert m.correlate_inventory(r,check(desc()))['status'] == 'INVENTORY_INCONCLUSIVE'


def test_unknown_pid_can_match_without_authentication():
    r = fixture(); r['candidates'][0].update(model='VID_1C6E&PID_ABCD',known_host_pid=False)
    r['assessment']='MINELAB_OTHER_PID'
    result=m.correlate_inventory(r,check(row(vid='0x1c6e',pid='0xabcd')))
    assert result['status']=='PID_SCOPE_MATCH' and not result['physical_identity_verified']


def test_multiple_pids():
    r=fixture(); other=dict(r['candidates'][0],model='VID_1C6E&PID_1321')
    r['candidates'].append(other);r['observed'].append(other)
    assert m.correlate_inventory(r,check(desc()))['status']=='AMBIGUOUS_SCOPE'


@pytest.mark.parametrize('model',['VID_1C6E&PID_1320&PID_1321','VID_1C6E&VID_1234&PID_1320'])
def test_ambiguous_tokens_not_used(model):
    r=fixture();r['candidates'][0]['model']=model
    assert m.correlate_inventory(r,check(desc()))['status']=='INVENTORY_INCONCLUSIVE'


def test_duplicate_json_keys(tmp_path):
    p=tmp_path/'inventory.json';p.write_text('{"schema":3,"schema":3}')
    with pytest.raises(ValueError,match='Duplicate'):m.load_inventory(p)


def test_inventory_size(tmp_path,monkeypatch):
    p=tmp_path/'inventory.json';p.write_bytes(b'12345');monkeypatch.setattr(m,'INVENTORY_LIMIT',4)
    with pytest.raises(ValueError,match='size'):m.load_inventory(p)


def test_invalid_inventory_blocks_dissector(tmp_path,monkeypatch):
    p=tmp_path/'inventory.json';p.write_text('{}')
    monkeypatch.setattr(m.subprocess,'run',lambda *a,**k:pytest.fail('unexpected invocation'))
    with pytest.raises(ValueError):m.inspect_capture(tmp_path/'unused','tshark',p)


def test_bound_inventory_snapshot(tmp_path,monkeypatch):
    cap=tmp_path/'cap.pcapng';cap.write_bytes(b'capture')
    inv=tmp_path/'inventory.json';raw=b'\xef\xbb\xbf'+json.dumps(fixture()).encode();inv.write_bytes(raw)
    def fake(cmd,**kwargs):
        inv.write_text('{}');kwargs['stdout'].write(desc().encode());return subprocess.CompletedProcess(cmd,0)
    monkeypatch.setattr(m.subprocess,'run',fake)
    result=m.inspect_capture(cap,'tshark',inv)
    assert result['inventory_sha256']==hashlib.sha256(raw).hexdigest()
    assert result['inventory_correlation']['status']=='PID_SCOPE_MATCH'
    assert str(inv) not in json.dumps(result)
