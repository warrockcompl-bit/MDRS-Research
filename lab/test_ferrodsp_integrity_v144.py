"""Synthetic regression: pinned bytes must be the bytes actually analyzed."""
import hashlib
from pathlib import Path

import numpy as np
import pytest

import ferrodsp_background_audit as bg
import ferrodsp_reference_regression as reg
import ferrodsp_target_audit as target
import ferrodsp_anchor_audit as anchor
from test_ferrodsp_reference_regression import fixture as reference_fixture, iq_from_features
from test_ferrodsp_target_audit import fixture as target_fixture


def source_fixture():
    t = np.arange(1000) / 100
    return dict(time_s=t, iq=iq_from_features(reference_fixture(len(t))),
                valid=np.ones(len(t), bool), timing_guard=np.zeros(len(t), bool),
                phase_step_windows=np.zeros(len(t), bool),
                labels=np.array(['0I','0Q','1I','1Q','2I','2Q','3I','3Q']),
                protocol=np.array('ferrodsp-am-iq-v1'))


def blob(raw):
    return hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()


@pytest.mark.parametrize('module', [bg, reg, target, anchor])
def test_replaced_path_after_read(tmp_path, monkeypatch, module):
    """Deterministically replace path after snapshot, before decode."""
    path=tmp_path/'source.npz'
    stage='rx_copper_parallel_01'
    is_target=module in (target, anchor)
    data=target_fixture() if is_target else source_fixture()
    np.savez(path, **data)
    digest=blob(path.read_bytes())
    if is_target:
        monkeypatch.setitem(module.STAGES, stage, (digest, 10.))
        args=(path, stage)
        expected=module.audit(data,10.)
        replacement=dict(data,phase_deg=data['phase_deg']*3)
    else:
        monkeypatch.setattr(module,'BLOB_SHA',digest)
        args=(path,)
        expected=module.audit(data)
        replacement=dict(data,iq=data['iq'].copy())
        replacement['iq'][500:,0:2]*=-2
    original_read=Path.read_bytes
    def read_and_replace(self):
        raw=original_read(self)
        if self==path:
            np.savez(self,**replacement)
        return raw
    monkeypatch.setattr(Path,'read_bytes',read_and_replace)
    actual=module.load_pinned(*args)
    assert actual['sha']==digest
    assert all(actual[k]==v for k,v in expected.items())


@pytest.mark.parametrize('bad_indices, expected', [([550],1),([550,551,552],1),([550,552],2),([550,551,700],2),([999],0),([400],0)])
def test_nonfinite_gap_accounting(bad_indices,expected):
    data=target_fixture();data['phase_deg'][bad_indices]=np.nan
    assert target.audit(data,10.)['gaps']==expected
    assert anchor.audit(data,10.)['gaps']==expected


def test_missing_timestamps_and_invalid_run_count_once():
    data=target_fixture();data['phase_deg'][550:553]=np.nan
    keep=np.ones(len(data['t']),bool);keep[553:556]=False
    data={k:v[keep] for k,v in data.items()}
    assert target.audit(data,10.)['gaps']==1
