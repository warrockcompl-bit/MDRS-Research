import numpy as np
import pytest
from ferrodsp_target_audit import audit, load_pinned, STAGES


def fixture():
    t=np.arange(1000)*.02
    x=.001*np.sin(t*10)
    x[(t>=12)&(t<16)]-=.05
    return dict(t=t,phase_deg=x,base=(t<8),active=(t>=10))


def test_step_freeze():
    r=audit(fixture(),10.)
    assert r['results'][2]['retention']>r['results'][1]['retention']
    assert abs(r['results'][2]['retention']-1)<.03


def test_fixed_identity():
    r=audit(fixture(),10.)
    assert r['results'][0]['retention']==1 and r['results'][0]['pre_n']==100


def test_gap():
    d=fixture(); keep=(d['t']<11)|(d['t']>11.1)
    r=audit({k:v[keep] for k,v in d.items()},10.)
    assert r['gaps']==1


def test_invalid_sample():
    d=fixture(); d['phase_deg'][600]=np.nan
    assert audit(d,10.)['active']==499


@pytest.mark.parametrize('case',['future_fit','overlap','wrong_mask','reverse_time','no_fit','no_active','zero_peak'])
def test_invalid(case):
    d=fixture()
    if case=='future_fit': d['base'][450]=True
    if case=='overlap': d['active'][10]=True
    if case=='wrong_mask': d['base']=d['base'].astype(int)
    if case=='reverse_time': d['t'][10]=d['t'][9]
    if case=='no_fit': d['base'][:]=False
    if case=='no_active': d['active'][:]=False
    if case=='zero_peak': d['phase_deg'][:]=0
    with pytest.raises(ValueError): audit(d,10.)


def test_wrong_blob(tmp_path):
    p=tmp_path/'x.npz'; np.savez(p,**fixture())
    with pytest.raises(ValueError,match='Git blob'): load_pinned(p,next(iter(STAGES)))
