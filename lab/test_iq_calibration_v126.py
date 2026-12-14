import numpy as np
import pytest
from iq_affine_calibration import fit, validate
from mis_causal_id import anchors
from mis_sequential_audit import feature_windows


def transfer(z, m, b):
    x=np.column_stack((z.real,z.imag))@m+b
    return x[:,0]+1j*x[:,1]

@pytest.mark.parametrize('matrix', [np.eye(2), [[1.05,.2],[-.1,.85]], [[-1,0],[0,1]]])
def test_affine_exact(matrix):
    r=np.exp(1j*np.arange(8)*np.pi/4)
    v=.3*np.exp(1j*(np.arange(13)+.5)*2*np.pi/13)
    b=[.05,-.1]; c=fit(r,transfer(r,matrix,b))
    assert validate(c,v,transfer(v,matrix,b),min_amplitude=.01)['max_phase_deg']<1e-10
    np.testing.assert_allclose(c.correct(transfer(v,matrix,b)),v,atol=1e-12)

@pytest.mark.parametrize('r,y', [(np.arange(8),np.arange(8)),(np.ones(8),np.ones(8)),(np.exp(1j*np.arange(8)),np.ones(8)),(np.ones(4)*np.nan,np.ones(4)),(np.arange(3),np.arange(3))])
def test_reject(r,y):
    with pytest.raises(ValueError): fit(r,y)

def test_independent_validation_detects_drift():
    r=np.exp(1j*np.arange(8)*np.pi/4); c=fit(r,r)
    v=.3*np.exp(1j*(np.arange(13)+.5)*2*np.pi/13)
    q=validate(c,v,v*np.exp(1j*np.deg2rad(5)),min_amplitude=.01)
    assert q['max_phase_deg']==pytest.approx(5)

def test_zero_phase_excluded():
    r=np.exp(1j*np.arange(8)); c=fit(r,r)
    q=validate(c,[0j],[0j],min_amplitude=.01)
    assert q['excluded_phase']==1 and q['max_phase_deg'] is None

@pytest.mark.parametrize('second', [0j,complex('nan'),complex('inf')])
def test_single_independent(second):
    t=np.arange(600); z=np.exp(-.5*((t-240)/16)**2)*np.exp(.7j)
    a=anchors(z[:,None],[0,1],.1,1)
    b=anchors(np.column_stack((z,np.full((600,4),second))),[0,1],.1,1)
    assert a[0]==b[0] and a[1]['32'] is not None
    np.testing.assert_array_equal(a[1]['32'][0],b[1]['32'][0])

def test_sequential_missing_simultaneous():
    t=np.arange(600); z=np.zeros((600,5),complex)
    z[:,0]=np.exp(-.5*((t-240)/16)**2)*np.exp(.7j)
    _,f,_=feature_windows(z,[0,1],.1)
    assert f['single'] is not None and f['simultaneous'] is None

@pytest.mark.parametrize('shape', [1,2,5])
def test_sequential_missing_or_invalid_auxiliary(shape):
    t=np.arange(600); z=np.full((600,shape),complex('nan'))
    z[:,0]=np.exp(-.5*((t-240)/16)**2)*np.exp(.7j)
    _,f,_=feature_windows(z,[0,1],.1)
    assert f['single'] is not None and all(f[m] is None for m in f if m!='single')

def test_benchmark_reproducible():
    from iq_calibration_bench import run
    a=run(trials=4); assert a==run(trials=4)
    assert a['results']['0.0']['corrected_max_phase_deg']['maximum']<1e-10
    assert a['results']['0.0']['post_calibration_drift_max_phase_deg']['maximum']==pytest.approx(5)
