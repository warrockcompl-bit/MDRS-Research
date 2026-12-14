"""Independent checks of cross-session evidence, not physical measurements."""
from range_sessions import PLAN, PREFIX, inventory, comparison, observation_fingerprint
from field_recorder import RANGE_PLAN_SHA, RANGE_SETTINGS, create, read, record


def make(root, suffix, seed=220, common='same setup', baseline='Recovery 2', count=40, response=lambda row: 'none'):
    path = root / (PREFIX + '-' + suffix * 32 + '.sqlite3')
    create(path, PLAN.read_bytes(), RANGE_PLAN_SHA, seed,
           {**RANGE_SETTINGS, 'common': common, 'baseline': baseline})
    for i, row in enumerate(read(path)['rows'][:count]):
        record(path, i, response(row))
    return path


def test_equal_observations_with_different_schedule(tmp_path):
    a = make(tmp_path, 'a', 220)
    b = make(tmp_path, 'b', 221)
    assert read(a)['schedule_sha'] != read(b)['schedule_sha']
    assert observation_fingerprint(read(a)) == observation_fingerprint(read(b))
    text = comparison(inventory(tmp_path))
    assert 'identyczne obserwacje wedlug identyfikatorow prob' in text
    assert 'identyczny harmonogram:' not in text
    assert 'Liczba grup zapisanych warunkow: 1.' in text


def test_equal_schedule_with_different_observations(tmp_path):
    a = make(tmp_path, 'a')
    b = make(tmp_path, 'b', response=lambda row: 'nonferrous')
    assert observation_fingerprint(read(a)) != observation_fingerprint(read(b))
    text = comparison(inventory(tmp_path))
    assert 'identyczny harmonogram:' in text
    assert 'identyczne obserwacje wedlug identyfikatorow prob' not in text


def test_no_evidence_for_empty_sessions(tmp_path):
    a = make(tmp_path, 'a', count=0)
    make(tmp_path, 'b', count=0)
    assert observation_fingerprint(read(a)) is None
    text = comparison(inventory(tmp_path))
    assert 'identyczne obserwacje' not in text
    assert text.count('sesja nieukonczona') == 2


def test_partial_observations_retain_trial_identity(tmp_path):
    a = make(tmp_path, 'a', 220, count=1)
    b = make(tmp_path, 'b', 221, count=1)
    assert read(a)['rows'][0] != read(b)['rows'][0]
    assert observation_fingerprint(read(a)) != observation_fingerprint(read(b))


def test_mismatched_setups_and_labels(tmp_path):
    make(tmp_path, 'a', count=0)
    make(tmp_path, 'b', common='different gap', count=0)
    make(tmp_path, 'c', baseline='Recovery 1', count=0)
    make(tmp_path, 'd', count=0)
    text = comparison(inventory(tmp_path))
    assert 'Liczba grup zapisanych warunkow: 3.' in text
    assert text.count('Grupa zapisanych warunkow: 1') == 2
    assert 'nie traktuj sesji jako bezposrednio porownywalnych' in text
    assert 'zapisane etykiety A/B nie odpowiadaja' in text


def test_comparison_does_not_change_session_bytes(tmp_path):
    p = make(tmp_path, 'a', count=3)
    before = p.read_bytes()
    assert comparison(inventory(tmp_path)) == comparison(inventory(tmp_path))
    assert p.read_bytes() == before


def test_exact_duplicate_despite_different_first_matches(tmp_path):
    make(tmp_path, 'a', 220)
    make(tmp_path, 'b', 221, response=lambda row: 'nonferrous')
    make(tmp_path, 'c', 220, response=lambda row: 'nonferrous')
    make(tmp_path, 'd', 220, response=lambda row: 'nonferrous')
    text = comparison(inventory(tmp_path))
    assert text.count('identyczny harmonogram i zapis obserwacji w innej sesji') == 1
