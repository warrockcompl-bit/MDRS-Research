import numpy as np
import pytest
from ferrodsp_reference_regression import (features, center, fit_reference,
    residuals, leakage_bound, audit, stats, load_pinned)


def iq_from_features(x):
    z = np.exp(x[:, ::2] + 1j * x[:, 1::2])
    out = np.empty_like(x)
    out[:, ::2], out[:, 1::2] = z.real, z.imag
    return out


def fixture(n=600, seed=7):
    rng = np.random.default_rng(seed)
    x = rng.normal(0, .002, size=(n, 8))
    x[:, [0, 1, 2, 3, 6, 7]] = x[:, [4, 5]] @ np.array([[1, .3, .8, -.4, .3, .2], [.2, .9, 1.5, .5, -.2, .8]])
    return x


def test_regression_reduces_known_coupled_noise():
    model = fit_reference(iq_from_features(fixture()))
    raw, unit, reg = residuals(iq_from_features(fixture(seed=8)), model)
    assert np.linalg.norm(reg) < .15 * np.linalg.norm(raw)
    assert np.linalg.norm(reg) < np.linalg.norm(unit)


def test_phase_wrap():
    x = fixture(); x[:, 1::2] += np.pi
    model = fit_reference(iq_from_features(x))
    raw, _, reg = residuals(iq_from_features(x), model)
    assert np.max(abs(raw)) < .03
    assert np.linalg.norm(reg) < .15 * np.linalg.norm(raw)


def test_prefix_and_frozen_model():
    x = iq_from_features(fixture()); model = fit_reference(x[:200]); original = [v.copy() for v in model]
    a = residuals(x[200:], model)
    b = residuals(x[200:400], model)
    for v, w in zip(a, b): np.testing.assert_allclose(v[:200], w, atol=1e-14)
    for v, w in zip(model, original): np.testing.assert_array_equal(v,w)


def test_target_free_witness_preserves_target():
    x = fixture(); model = fit_reference(iq_from_features(x))
    y = x.copy(); y[:, 0] += .01; y[:, 3] -= .02
    a = residuals(iq_from_features(x), model)[2]
    b = residuals(iq_from_features(y), model)[2]
    np.testing.assert_allclose(b-a, np.tile([.01,0,0,-.02,0,0], (len(x),1)), atol=2e-15)


def test_leakage_and_bound():
    x = fixture(); model = fit_reference(iq_from_features(x))
    y = x.copy(); d = np.array([.003,.004]); y[:, 4:6] += d
    a = residuals(iq_from_features(x), model)[2]; b = residuals(iq_from_features(y), model)[2]
    np.testing.assert_allclose(b-a, np.tile(-d @ model[2], (len(x),1)), atol=2e-15)
    assert np.all(np.abs(b-a) <= leakage_bound(model[2], np.linalg.norm(d)) + 1e-14)


def test_aligned_target_can_be_cancelled():
    x = fixture(); model = fit_reference(iq_from_features(x)); y = x.copy()
    d = np.array([.01,.02]); y[:, 4:6] += d; y[:, [0,1,2,3,6,7]] += d @ model[2]
    np.testing.assert_allclose(residuals(iq_from_features(x), model)[2], residuals(iq_from_features(y),model)[2], atol=3e-15)


def test_shift_in_reference_coupling_can_worsen():
    x = fixture(); model = fit_reference(iq_from_features(x)); y = x.copy()
    y[:, [0,1,2,3,6,7]] *= -1
    raw, _, reg = residuals(iq_from_features(y), model)
    assert np.linalg.norm(reg) > np.linalg.norm(raw)


@pytest.mark.parametrize('bad', [np.zeros((30,8)), np.ones((30,7)), np.full((30,8),np.nan), np.ones((30,8)), np.ones((10,8))])
def test_reject_invalid_fit(bad):
    with pytest.raises(ValueError): fit_reference(bad)


@pytest.mark.parametrize('norm', [-1, np.nan, np.inf])
def test_invalid_bound(norm):
    with pytest.raises(ValueError): leakage_bound(np.ones((2,6)),norm)


def test_audit_masks_and_fit_split():
    x = fixture(1000); t=np.arange(len(x))*.01
    valid=np.ones(len(x),bool); valid[20:30]=False; guard=np.zeros_like(valid); guard[550:560]=True
    step=np.zeros_like(valid); step[600:605]=True
    d=dict(time_s=t,iq=iq_from_features(x),valid=valid,timing_guard=guard,phase_step_windows=step)
    r=audit(d); assert r['train']==490 and r['held']==485 and len(r['fit'])==6
    d['iq'][500:] = iq_from_features(fixture(500,seed=9)); s=audit(d)
    for a,b in zip(r['fit'],s['fit']): assert a['w']==b['w'] and a['calibration']==b['calibration']


def test_pin_reject(tmp_path):
    p=tmp_path/'bad.npz'; p.write_bytes(b'not the file')
    with pytest.raises(ValueError): load_pinned(p)
