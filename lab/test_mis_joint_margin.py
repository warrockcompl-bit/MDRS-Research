"""Independent grid/vertex checks for joint gain/phase bounds."""
from itertools import product
import numpy as np
import pytest
from mis_joint_margin import signed_bounds, absolute_bounds, envelope, smooth_envelope, classify
from mis_phase_margin import extrema


def test_signed_extrema_grid():
    a,b=np.random.default_rng(128).normal(size=(2,128))
    for d,g in ((0,0),(.1,.001),(1,.02),(45,.2),(90,.7)):
        t=np.deg2rad(np.linspace(-d,d,2049));y=a[:,None]*np.cos(t)+b[:,None]*np.sin(t)
        lo,hi=signed_bounds(a,b,d,g)
        grid=np.stack([y*(1-g),y*(1+g)])
        np.testing.assert_array_less(grid.min(axis=(0,2))-lo+1e-12, np.full(128,.00001))
        np.testing.assert_array_less(hi-grid.max(axis=(0,2))+1e-12, np.full(128,.00001))
        assert np.all(lo<=grid.min(axis=(0,2))+1e-12)
        assert np.all(hi>=grid.max(axis=(0,2))-1e-12)


def test_zero_gain_matches_v124():
    a,b=np.random.default_rng(128).normal(size=(2,256))
    for d in (0,.1,.5,1,5,45,90):
        x=absolute_bounds(*signed_bounds(a,b,d,0))
        y=extrema(a,b,d)
        np.testing.assert_allclose(x,y,atol=1e-14)


def test_independent_gain_vertices_and_asymmetric_kernel():
    a=np.array([3.,-1.,2.,-4.,5.]); b=np.zeros_like(a); k=np.array([1.,-2.,.5])
    lo,hi=envelope(a,b,k,0,.2,True)
    all_y=np.array([np.convolve(a*np.array(g),k,'valid') for g in product((.8,1.2),repeat=len(a))])
    np.testing.assert_allclose(lo,all_y.min(axis=0),atol=1e-12)
    np.testing.assert_allclose(hi,all_y.max(axis=0),atol=1e-12)


def test_zero_slew_matches_constant():
    rng=np.random.default_rng(128);a,b=rng.normal(size=(2,60));k=rng.normal(size=9)
    np.testing.assert_allclose(smooth_envelope(a,b,k,3,.1,0,0),envelope(a,b,k,3,.1,False),atol=1e-12)


def test_random_slew_sequences_and_nested_intervals():
    rng=np.random.default_rng(129)
    for _ in range(120):
        a,b=rng.normal(size=(2,97));k=rng.normal(size=17)
        d,g,ds,gs=2.,.05,.05,.001
        lo,hi=smooth_envelope(a,b,k,d,g,ds,gs)
        f0,f1=envelope(a,b,k,d,g,True);c0,c1=envelope(a,b,k,d,g,False)
        assert np.all(lo>=f0) and np.all(hi<=f1) and np.all(lo<=c0) and np.all(hi>=c1)
        for _ in range(12):
            t=np.deg2rad(np.clip(rng.uniform(-d,d)+np.cumsum(rng.uniform(-ds,ds,len(a))),-d,d))
            gain=1+np.clip(rng.uniform(-g,g)+np.cumsum(rng.uniform(-gs,gs,len(a))),-g,g)
            y=np.convolve(gain*(a*np.cos(t)+b*np.sin(t)),k,'valid')
            assert np.all(lo<=y+1e-12) and np.all(hi>=y-1e-12)


def test_phase_on_dc_does_not_commute_with_fir():
    a=np.zeros(3);b=np.ones(3)*100;k=[1,-1]
    c=absolute_bounds(*envelope(a,b,k,1,0,False));v=absolute_bounds(*envelope(a,b,k,1,0,True))
    assert np.max(c[1])<1e-9 and np.min(v[1])>3


@pytest.mark.parametrize('d,g',[(-1,0),(91,0),(np.nan,0),(0,-1),(0,1),(0,np.inf)])
def test_invalid_bounds(d,g):
    with pytest.raises(ValueError): signed_bounds(1,2,d,g)


def test_invalid_window_slew_threshold():
    with pytest.raises(ValueError): envelope([1],[1],[1,2],0,0,False)
    with pytest.raises(ValueError): envelope([1],[np.nan],[1],0,0,False)
    with pytest.raises(ValueError): smooth_envelope([1],[1],[1],1,.1,-1,0)
    with pytest.raises(ValueError): classify(np.ones(193),np.ones(193),0,0,0,False)
