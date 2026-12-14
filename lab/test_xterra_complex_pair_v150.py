import numpy as np
import pytest
from xterra_complex_pair_v150 import Bank, complex_observe, matched, audit
from xterra_pair_resolution_v149 import coefficients, observe, TIME, N

def test_complex_observation_matches_magnitude():
    h=coefficients()[0]['fir49']; r=np.random.default_rng(14); z=r.normal(size=N)+1j*r.normal(size=N)
    np.testing.assert_allclose(abs(complex_observe(z,h)),observe(z,h),atol=1e-14)

def test_projection_against_lstsq():
    bank=Bank(coefficients()[0]['fir49'],(.01,)); a,i,j,_,_=bank.blocks[0]
    y=1.2j*a[20]+(.4+.5j)*a[24]+.01*np.random.default_rng(1).normal(size=len(TIME))
    p,d,loc=bank.fit(y[None,:]); energy=[]
    for u,v in zip(i,j):
        mat=a[[u,v]].T; coef=np.linalg.lstsq(mat,y,rcond=None)[0];energy.append(np.linalg.norm(mat@coef)**2)
    k=np.argmax(energy)
    np.testing.assert_allclose(p,[energy[k]],atol=1e-12)
    np.testing.assert_allclose(d,[energy[k]-max(abs(a@y)**2)],atol=1e-12)
    np.testing.assert_array_equal(loc[0],bank.centers[[i[k],j[k]]])

@pytest.mark.parametrize('phase',[0,1j,-1])
def test_exact_pair_and_rotation(phase):
    bank=Bank(coefficients()[0]['fir49']);a=bank.blocks[0][0];y=a[20]+(.4 if phase==0 else .4*phase)*a[24]
    p,d,loc=bank.fit(y[None,:]);q,e,l=bank.fit((y*np.exp(.71j))[None,:]);
    np.testing.assert_allclose(p,[np.linalg.norm(y)**2],atol=1e-12);assert d[0]>0
    np.testing.assert_allclose(p,q,atol=1e-12);np.testing.assert_allclose(d,e,atol=1e-12);np.testing.assert_array_equal(loc,l)
    assert matched(loc,bank.centers[[20,24]][None,:])[0]

def test_single_exact_and_zero():
    bank=Bank(coefficients()[0]['fir49']); a=bank.blocks[1][0]
    p,d,_=bank.fit(np.stack([a[25]*(1+1j),np.zeros(len(TIME))]));np.testing.assert_allclose(p,[2,0],atol=1e-12);np.testing.assert_allclose(d,0,atol=1e-12)

def test_invalid():
    h=coefficients()[0]['fir49'];bank=Bank(h)
    for widths in [(),(-.01,), (np.nan,)]:
        with pytest.raises(ValueError): Bank(h,widths)
    with pytest.raises(ValueError):bank.fit(np.zeros((1,59)))
    with pytest.raises(ValueError):complex_observe(np.zeros(N-1),h)
    with pytest.raises(ValueError):matched([[0,1]],[[1,0]])
    with pytest.raises(ValueError):matched([[0,np.nan]],[[0,1]])

def test_small_audit_reproducibility():
    a=audit(32,32,32,4); assert a==audit(32,32,32,4)
    for x in a['conditions'].values():
        assert len(x['pair'])==126
        for p in x['pair']:
            assert p['model']-p['peak']==p['model_only']-p['peak_only']
