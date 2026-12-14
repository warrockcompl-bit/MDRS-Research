import numpy as np
import pytest
from scipy.signal import firwin, remez
from xterra_pair_resolution_v149 import (coefficients, observe, threshold, resolved, noise, pulses, audit, N, TIME, PICK)


def test_exact_deployed_coefficients():
    h,sha=coefficients(); assert len(sha)==64
    np.testing.assert_allclose(h['fir49'],firwin(49,35,fs=480,window=('kaiser',5.65)),atol=1e-15,rtol=0)
    g=remez(41,[0,15,55,240],[1,0],fs=480);g/=g.sum()
    np.testing.assert_allclose(h['fir41'],g,atol=1e-12,rtol=0)

@pytest.mark.parametrize('key',['fir41','fir49','bypass'])
def test_center_alignment_and_full_support(key):
    h=coefficients()[0][key]; z=np.random.default_rng(9).normal(size=N)+1j*np.random.default_rng(10).normal(size=N)
    np.testing.assert_allclose(observe(z,h),abs(np.convolve(z,h)[PICK+(len(h)-1)//2]),atol=1e-14,rtol=0)
    x=np.ones(N,complex);np.testing.assert_allclose(observe(x,h),1,atol=1e-12,rtol=0)

def test_blank_quantile_and_insufficient_calibration():
    x=np.arange(1,101)[:,None];assert threshold(x)==96
    with pytest.raises(ValueError):threshold(x[:5])
    with pytest.raises(ValueError):threshold([[np.nan]])

def test_pair_strict_matching_and_valley():
    y=np.zeros((5,len(TIME)));y[:,20]=1;y[:,24]=.6
    y[1,21:24]=.55;y[2,35]=.9;y[3,24]=.1;y[4,24]=0;y[4,21]=.6
    c=np.tile(TIME[[20,24]],(5,1))
    assert resolved(y,.2,c).tolist()==[True,False,False,False,False]
    assert not resolved(y[:1],.2,c[:1]+.03)[0]

def test_invalid_inputs():
    with pytest.raises(ValueError):observe(np.zeros(N-1),[1])
    with pytest.raises(ValueError):resolved(np.zeros((1,len(TIME))),-.1)
    with pytest.raises(ValueError):resolved(np.zeros((1,len(TIME))),.1,[[.5,.4]])

def test_noise_and_target_reproducibility():
    for c in ('white','interference'):
        a=noise(np.random.default_rng(1),4,c);b=noise(np.random.default_rng(1),4,c)
        assert np.array_equal(a,b) and a.shape==(4,N)
    a,c=pulses(np.random.default_rng(2),5,.01,.035,.4,np.pi/2)
    np.testing.assert_allclose(c[:,1]-c[:,0],.035)
    assert np.max(a.imag)>0

def test_small_audit_deterministic_and_paired_accounting():
    a=audit(32,32,8);assert a==audit(32,32,8)
    for c in a['conditions'].values():
        assert len(c['pair'])==84
        for p in c['pair']:
            assert p['resolved_counts']['fir41']-p['resolved_counts']['fir49']==p['paired_41_only']-p['paired_49_only']
            assert all(0<=x<=8 for x in p['resolved_counts'].values())
