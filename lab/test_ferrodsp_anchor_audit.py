import numpy as np
import pytest
from ferrodsp_anchor_audit import audit, bounded_residual, drift_stress, load_pinned, STAGES
from test_ferrodsp_target_audit import fixture


def test_zero_cap_is_fixed():
    d=fixture(); r=audit(d,10.,0.)
    assert r['bounded']['retention']==1
    assert r['bounded']['active_over_gate']==r['results'][0]['active_over_gate']


@pytest.mark.parametrize('seed',range(10))
def test_bound_and_protected_threshold(seed):
    rng=np.random.default_rng(seed); t=np.arange(4000)*.02
    x=rng.normal(size=len(t))+2*np.sin(t)+np.linspace(0,10,len(t))
    e,d=bounded_residual(t,x,base=.2,sigma=1.,start=0.)
    assert np.max(abs(d))<=1+1e-12
    assert np.max(abs(e-(x-.2)))<=1+1e-12
    assert np.all(abs(e[abs(x-.2)>6+1e-12])>5)


def test_causal_prefix():
    t=np.arange(1000)*.02;x=np.sin(t)
    a,_=bounded_residual(t,x,base=0.,sigma=1.,start=0.)
    b,_=bounded_residual(t[:500],x[:500],base=0.,sigma=1.,start=0.)
    np.testing.assert_array_equal(a[:500],b)


def test_gap_and_invalid_sample():
    t=np.array([0.,.02,.04,.1,.12,.14,.16]);x=np.array([1.,1.,np.nan,1.,1.,1.,1.])
    e,d=bounded_residual(t,x,base=0.,sigma=1.,start=0.)
    assert np.isnan(e[2]); assert d[3]==d[4]; assert d[5]>d[4]


def test_drift_counterexample():
    r=drift_stress()[-1]; assert r['bounded_over']>0 and r['ema_over']==0


@pytest.mark.parametrize('kw',[{'sigma':0.},{'sigma':float('nan')},{'cap_sigma':-1.},{'cap_sigma':float('inf')},{'start':float('nan')}])
def test_invalid(kw):
    params=dict(base=0.,sigma=1.,start=0.);params.update(kw)
    with pytest.raises(ValueError): bounded_residual(np.array([0.,.02]),np.array([0.,1.]),**params)


def test_wrong_blob(tmp_path):
    p=tmp_path/'x.npz';np.savez(p,**fixture())
    with pytest.raises(ValueError,match='Git blob'):load_pinned(p,next(iter(STAGES)))
