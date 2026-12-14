import numpy as np
import pytest
from iq_affine_calibration import fit,validate
from iq_calibration_guard import Limits,Session,assess

R=np.exp(1j*np.arange(16)*2*np.pi/16)
H=.5*np.exp(1j*(np.arange(16)+.37)*2*np.pi/16)
L=Limits(.01,1,.05,4,5)


def test_collapsed_phase_previously_excluded():
    y=H.copy(); y[0]=0
    cal=fit(R,R)
    old=validate(cal,H,y,min_amplitude=.01)
    assert old['max_phase_deg']<1e-10 and old['excluded_phase']==1
    q=assess(cal,H,y,L)
    assert not q['accepted'] and q['collapsed']==1 and 'collapsed_output' in q['failures']


def test_well_conditioned_low_gain_rejected():
    cal=fit(R,R*.001)
    assert cal.receiver_condition==pytest.approx(1)
    q=assess(cal,H,H*.001,L)
    assert not q['accepted'] and q['failures']==['inverse_gain']


def test_accept_and_expire():
    s=Session(L); assert s.correct(0,H) is None
    assert s.refresh(1,R,R,H,H)['accepted']
    np.testing.assert_allclose(s.correct(6,H),H,atol=1e-14)
    assert s.correct(6.00001,H) is None
    assert s.correct(7,H) is None


def test_failed_refresh_clears_previous():
    s=Session(L); assert s.refresh(0,R,R,H,H)['accepted']
    assert not s.refresh(1,R,R,H,H*1j)['accepted']
    assert s.correct(2,H) is None
    assert s.refresh(3,R,R,H,H)['accepted']
    assert s.correct(4,H) is not None


def test_invalid_refresh_and_data():
    s=Session(L); s.refresh(0,R,R,H,H)
    assert not s.refresh(1,R,R*0,H,H)['accepted']
    assert s.correct(2,H) is None
    s.refresh(3,R,R,H,H)
    assert s.correct(4,[complex('nan')]) is None
    assert s.correct(5,H) is None


def test_causal():
    s=Session(L); s.refresh(5,R,R,H,H)
    with pytest.raises(ValueError): s.correct(4,H)
    with pytest.raises(ValueError): s.refresh(float('nan'),R,R,H,H)


def test_low_reference_count_and_amplitude_error():
    cal=fit(R,R)
    assert 'insufficient_reference' in assess(cal,H[:7],H[:7],L)['failures']
    q=assess(cal,H,H*1.2,L)
    assert q['failures']==['relative_rms']

@pytest.mark.parametrize('args',[(0,1,.1,4,1),(.01,181,.1,4,1),(.01,1,.1,4,float('inf')),(.01,1,.1,4,1,True)])
def test_limits(args):
    with pytest.raises(ValueError): Limits(*args)


def test_drift_benchmark():
    from iq_drift_bench import run
    r=run(trials=1); assert r==run(trials=1)
    for scenario in r['results'].values():
        for period,q in scenario['refresh'].items():
            assert q['total']==241 and q['attempts']==60//int(period)+1
            assert q['available']==241 and q['accepted']==q['attempts']
        assert scenario['refresh']['1']['phase']['max_deg']<scenario['static']['max_deg']
    assert r['results']['2.0']['refresh']['1']['phase']['max_deg']>1  # between refreshes


def test_invalid_reference_refresh_no_correction_until_recovered():
    s=Session(L)
    for t in range(100):
        valid=t%3!=1
        q=s.refresh(t,R,R,H,H if valid else np.zeros_like(H))
        assert q['accepted']==valid
        assert (s.correct(t+.25,H) is not None)==valid
