import hashlib
import subprocess
from pathlib import Path
import pytest
import xterra_usb_capture_review as m


def row(f=1, sec='1', interface='0', bus='2', addr='7', vid='', pid='', ep='0x81', transfer='0x01', length='64', size='91', cap='91'):
    return '\t'.join(map(str,(f, sec, interface, bus, addr, vid, pid, ep, transfer, length, size, cap)))+'\n'


def desc(f=1, **kwargs):
    return row(f, vid='0x1c6e', pid='0x1320', **kwargs)


def check(*rows):
    return m.review(list(m.parse_rows(rows)))


def test_metadata_scope():
    r = check(row(1),desc(2),row(3),row(4,ep='0x01'),row(5,bus='3'),row(6,cap='90'))
    c = r['candidates'][0]
    assert c['frames_after_first_descriptor']==4
    assert c['truncated_frames']==1
    assert c['known_host_pid'] and not r['native_link_verified'] and not r['payload_exported']
    assert not r['continuous_session_verified']


@pytest.mark.parametrize('key,value',[('sec','2'),('interface','1'),('bus','3'),('addr','8')])
def test_scope_isolation(key,value):
    assert check(desc(),row(2,**{key:value}))['candidates'][0]['frames_after_first_descriptor']==1


def test_conflict():
    c=check(desc(),row(2,vid='0x1234',pid='0x5678'))['candidates'][0]
    assert c['conflicting_identity'] and not c['metadata_scope_available']
    assert c['endpoint_transfer_lengths']==[]


@pytest.mark.parametrize('kwargs',[{'sec':''},{'interface':''},{'addr':'0'}])
def test_incomplete_scope(kwargs):
    assert not check(desc(**kwargs))['candidates'][0]['metadata_scope_available']


def test_no_descriptor():
    assert check(row())['status']=='NO_MINELAB_DESCRIPTOR'


def test_unknown_minelab_pid():
    c=check(row(vid='0x1c6e',pid='0xabcd'))['candidates'][0]
    assert not c['known_host_pid'] and c['host_pid_candidates']==['ABCD']


@pytest.mark.parametrize('kwargs',[{'ep':'1,2'},{'vid':'secret'},{'vid':'0x1c6e'},{'addr':'128'},{'cap':'92'},{'length':'-1'},{'bus':''}])
def test_invalid(kwargs):
    with pytest.raises(ValueError):check(row(**kwargs))


def test_duplicate_frame():
    with pytest.raises(ValueError):check(row(),row())


def test_snapshot_and_command(tmp_path,monkeypatch):
    src=tmp_path/'cap.pcap';src.write_bytes(b'original')
    paths=[]
    def fake(cmd,**kwargs):
        assert cmd[1:3]==['-n','-r'] and '-i' not in cmd and '-w' not in cmd
        snap=Path(cmd[3]);paths.append(snap);assert snap.read_bytes()==b'original'
        src.write_bytes(b'changed')
        assert snap.read_bytes()==b'original'
        assert all(x not in cmd for x in ('usb.capdata','usb.urb_id','frame.time_epoch'))
        kwargs['stdout'].write(desc().encode())
        return subprocess.CompletedProcess(cmd,0)
    monkeypatch.setattr(m.subprocess,'run',fake)
    report=m.inspect_capture(src,'tshark')
    assert report['capture_sha256']==hashlib.sha256(b'original').hexdigest()
    assert report['capture_bytes']==8
    assert report['status']=='CANDIDATES'
    assert not paths[0].exists()
    assert not any('path' in k or 'temp' in k for k in report)


def test_failed_tshark(tmp_path,monkeypatch):
    src=tmp_path/'cap.pcap';src.write_bytes(b'original')
    monkeypatch.setattr(m.subprocess,'run',lambda *a,**kw:subprocess.CompletedProcess(a,1))
    with pytest.raises(ValueError):m.inspect_capture(src,'tshark')


def test_size_limit(tmp_path,monkeypatch):
    src=tmp_path/'cap.pcap';src.write_bytes(b'original')
    monkeypatch.setattr(m,'LIMIT',4)
    with pytest.raises(ValueError):m.inspect_capture(src,'tshark')


def test_row_limit(monkeypatch):
    monkeypatch.setattr(m,"MAX_ROWS",1)
    with pytest.raises(ValueError):check(desc(),row(2))
