import numpy as np
import pytest
from ferrodsp_background_audit import audit, load_pinned, wrap


def fixture():
    t=np.arange(1000)*.01
    # Known common phase drift; channel-specific drift absent.
    phase=np.deg2rad(179 + .1*t[:,None] + np.array([0,20,30,40]))
    z=np.exp(1j*phase)
    iq=np.empty((len(t),8)); iq[:,::2]=z.real; iq[:,1::2]=z.imag
    return dict(time_s=t,iq=iq,valid=np.ones(len(t),bool),
        timing_guard=np.zeros(len(t),bool),phase_step_windows=np.zeros(len(t),bool))


def test_common_drift_and_causality():
    d=fixture(); r=audit(d)
    assert r['fit']==500 and r['held']==500
    assert r['stats'][0]['held_rms_deg']>.4
    assert r['stats'][1]['held_rms_deg']<1e-10
    base=r['stats'][0]['base']
    d['iq'][500:,0::2]*=-1; d['iq'][500:,1::2]*=-1
    assert audit(d)['stats'][0]['base']==base


def test_masks_no_interpolation():
    d=fixture();d['valid'][20:25]=False;d['timing_guard'][600:604]=True
    d['phase_step_windows'][700:703]=True;d['iq'][800]=np.nan;d['iq'][900,4:6]=0
    r=audit(d)
    assert r['cnt']['eligible']==986
    assert r['cnt']['nonfinite_eligible']==2
    assert r['gaps']==[5,4,3,1,1]
    assert sum(r['segments'])==986


@pytest.mark.parametrize('kind',['shape','mask','time','gap','fit','held'])
def test_reject(kind):
    d=fixture()
    if kind=='shape':d['iq']=d['iq'][:,:7]
    elif kind=='mask':d['valid']=d['valid'].astype(int)
    elif kind=='time':d['time_s'][1]=0
    elif kind=='gap':d['time_s'][10:]+=.01
    elif kind=='fit':d['valid'][:500]=False
    elif kind=='held':d['valid'][500:]=False
    with pytest.raises(ValueError):audit(d)


def test_wrong_blob(tmp_path):
    p=tmp_path/'wrong.npz';np.savez(p,**fixture())
    with pytest.raises(ValueError,match='pinned'):load_pinned(p)


def test_wrap():
    np.testing.assert_array_equal(wrap(np.array([181.,-181.,360.])),[-179.,179.,0.])
