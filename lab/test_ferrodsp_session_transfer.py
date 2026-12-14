import numpy as np
import pytest
from ferrodsp_session_transfer import evaluate, frozen_weights, load_pinned


def sample():
    rng = np.random.default_rng(143)
    n = 800
    f = rng.normal(0, 1e-4, (n, 8))
    f[:, 0] += f[:,4]
    f[:, 1] += f[:,5]
    z = np.exp(f[:,::2] + 1j*(f[:,1::2] + [3.14159, .3, -.5, .2]))
    iq = np.empty((n,8)); iq[:,::2] = z.real; iq[:,1::2] = z.imag
    return {'signals__time_s': np.arange(n)/100., 'signals__iq':iq,
            'signals__valid':np.ones(n,bool), 'signals__timestamp_valid':np.ones(n,bool),
            'signals__phase_valid':np.ones((n,4),bool)}


def test_fixed_split_and_wrapping():
    r = evaluate(sample(), frozen_weights())
    assert (r['train'],r['held'],r['eligible'],r['gaps']) == (500,300,800,0)
    assert len(r['fit']) == 6 and all(len(x['held']) == 4 for x in r['fit'])


def test_frozen_zero_equals_raw():
    r = evaluate(sample(), np.zeros((2,6)))
    assert all(x['held'][0] == x['held'][2] for x in r['fit'])


def test_held_values_do_not_fit():
    d = sample(); r = evaluate(d, frozen_weights())
    d['signals__iq'][500:,0:2] *= 1.2
    s = evaluate(d, frozen_weights())
    assert r['scale'] == s['scale']
    assert [x['local_weights'] for x in r['fit']] == [x['local_weights'] for x in s['fit']]
    assert r['fit'][0]['held'] != s['fit'][0]['held']


@pytest.mark.parametrize('mask', ['valid','timestamp_valid','phase_valid'])
def test_masks(mask):
    d = sample(); d['signals__'+mask][600] = False; d['signals__iq'][600] = np.nan
    r = evaluate(d, frozen_weights())
    assert (r['eligible'],r['held'],r['gaps']) == (799,299,1)


def test_nonfinite_eligible_rejected():
    d = sample(); d['signals__iq'][600,0] = np.nan
    with pytest.raises(ValueError): evaluate(d, frozen_weights())


def test_bad_clock_rejected():
    d = sample(); d['signals__time_s'][600] = d['signals__time_s'][599]
    with pytest.raises(ValueError): evaluate(d, frozen_weights())


def test_bad_mask_rejected():
    d = sample(); d['signals__phase_valid'] = np.ones((800,4))
    with pytest.raises(ValueError): evaluate(d, frozen_weights())


def test_missing_holdout_rejected():
    d = sample(); d['signals__valid'][500:] = False
    with pytest.raises(ValueError): evaluate(d, frozen_weights())


def test_bad_weights_rejected():
    with pytest.raises(ValueError): evaluate(sample(), np.zeros((6,2)))


def test_wrong_blob_rejected(tmp_path):
    p=tmp_path/'fake.npz'; p.write_bytes(b'not the source')
    with pytest.raises(ValueError, match='Git blob'): load_pinned(p)
