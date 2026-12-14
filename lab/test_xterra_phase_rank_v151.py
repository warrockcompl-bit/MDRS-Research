import numpy as np
import pytest
from xterra_phase_rank_v151 import phase_rank_energy, audit, stress_single
from xterra_complex_pair_v150 import complex_observe
from xterra_pair_resolution_v149 import TIME, T, coefficients

@pytest.mark.parametrize('phase',[0,.31,1.57,3.14])
def test_arbitrary_constant_phase_envelope(phase):
    h=coefficients()[0]['fir49']; env=np.sin(25*T)*np.exp(-((T-.5)/.045)**2)
    y=complex_observe(env*np.exp(1j*phase),h)[None,:]
    assert phase_rank_energy(y)[0]<1e-28

def test_rank_energy_known_orthogonal_and_rotation():
    y=np.zeros((1,len(TIME)),complex); y[0,1]=3; y[0,4]=2j
    for phi in (0,.29,1.4):
        np.testing.assert_allclose(phase_rank_energy(y*np.exp(1j*phi)),[4],atol=1e-13)

def test_identifiability_counterexample():
    # Two same-phase envelopes are exactly one arbitrary real envelope.
    a=np.exp(-((TIME-.43)/.025)**2); b=.6*np.exp(-((TIME-.49)/.025)**2)
    assert phase_rank_energy((a+b)[None,:])[0]==0
    # Conversely a single phase-varying response can equal two complex components.
    z=a+1j*b
    np.testing.assert_allclose(z,abs(z)*np.exp(1j*np.angle(z)),atol=1e-15)
    assert phase_rank_energy(z[None,:])[0]>0

@pytest.mark.parametrize('y',[np.zeros(60),np.zeros((2,59)),np.full((2,60),np.nan)])
def test_invalid(y):
    with pytest.raises(ValueError):phase_rank_energy(y)

def test_audit_small_reproducible_and_subset():
    a=audit(32,32,32,3); assert a==audit(32,32,32,3)
    for c in a['conditions'].values():
        for row in [c['blank'],*c['single'].values(),*c['pair']]:
            assert 0<=row['guarded']<=row['model']
        assert len(c['pair'])==168
