import csv
import hashlib
import io
import json
import math
from pathlib import Path

import pytest

from field_pilot import collect, prepare
from field_power import marginal_pass, paired_pass, power
from field_preflight import preflight
from field_schedule import schedule
from field_validation import assess, lower, upper


ROOT = Path(__file__).parent
PILOT = ROOT / 'field_plan_recovery_pilot_v187.json'
CONFIRM = ROOT / 'field_plan_recovery_confirmation_v188.json'
MODELS = ROOT / 'field_power_scenarios_v188.json'


def plan_input(path):
    raw = path.read_bytes()
    return raw, hashlib.sha256(raw).hexdigest()


@pytest.mark.parametrize('boundary', [-.05, .05])
def test_paired_tails_match_exhaustive_production_decisions(boundary):
    n, alpha, win, loss = 17, .0025, .37, .08
    terms = []
    for wins in range(n + 1):
        for losses in range(n - wins + 1):
            if lower(wins, n, alpha) - upper(losses, n, alpha) >= boundary:
                ties = n - wins - losses
                coefficient = math.comb(n, wins) * math.comb(n - wins, losses)
                terms.append(coefficient * win**wins * loss**losses * (1-win-loss)**ties)
    assert paired_pass(n, alpha, win, loss, boundary) == pytest.approx(math.fsum(terms), abs=1e-14)


@pytest.mark.parametrize('n,direction,boundary,p', [(400, 'max', .05, .01),
    (550, 'max', .05, .015), (650, 'min', .90, .98), (650, 'min', .80, .90)])
def test_marginal_tail_matches_production_bounds(n, direction, boundary, p):
    alpha = .0025
    k = next(k for k in range(n + 1) if lower(k, n, alpha) >= boundary) if direction == 'min' else (
        next(k for k in range(n, -1, -1) if upper(k, n, alpha) <= boundary))
    valid = range(k, n + 1) if direction == 'min' else range(k + 1)
    exact = math.fsum(math.comb(n, i)*p**i*(1-p)**(n-i) for i in valid)
    assert marginal_pass(n, alpha, p, boundary, direction) == pytest.approx(exact, abs=1e-12)


def test_frozen_plan_power_and_no_pilot_overlap():
    pilot, pilot_digest = plan_input(PILOT)
    confirmed, digest = plan_input(CONFIRM)
    models = json.loads(MODELS.read_bytes())
    original, new = json.loads(pilot), json.loads(confirmed)
    for old_stratum, new_stratum in zip(original['strata'], new['strata'], strict=True):
        assert set(old_stratum.pop('trial_ids')).isdisjoint(new_stratum.pop('trial_ids'))
        assert old_stratum == new_stratum
    pilot_result = power(pilot, pilot_digest, models)
    assert pilot_result['scenarios']['design']['joint_pass_upper'] == 0
    assert preflight(pilot, pilot_digest)['minimum_total_pairs_ideal'] == 291
    result = power(confirmed, digest, models)
    assert result['pairs'] == {'blank': 400, 'ferrous': 550, 'nonferrous': 650}
    assert result['one_sided_alpha'] == .0025
    assert result['scenarios']['design']['joint_pass_lower'] == pytest.approx(.92367827046)
    assert result['scenarios']['smaller_gain']['joint_pass_upper'] < .30
    assert result['scenarios']['more_false_calls']['joint_pass_upper'] < .24
    models['design']['mixed'][0][0] = .2
    with pytest.raises(ValueError, match='sum to 1'):
        power(confirmed, digest, models)


def test_full_confirmation_and_partial_are_distinct():
    raw, digest = plan_input(CONFIRM)
    master = schedule(raw, digest, 188)
    worksheet = list(csv.reader(io.StringIO(prepare(master, digest).decode('utf-8-sig'))))
    source = csv.DictReader(io.StringIO(master.decode('utf-8')))
    for row, record in zip(worksheet[1:], source, strict=True):
        row[2] = 'nonferrous' if (
            record['truth'] == 'nonferrous' and row[1] == 'B_RS3'
        ) else 'none'

    def worksheet_bytes():
        buffer = io.StringIO(newline='')
        csv.writer(buffer).writerows(worksheet)
        return buffer.getvalue().encode('utf-8-sig')

    full = collect(master, digest, worksheet_bytes(), require_complete=True)
    assert assess(raw, full, digest)['status'] == 'PASS'
    assert assess(raw, full, digest, descriptive=True)['status'] == 'DESCRIPTIVE_COMPLETE'

    worksheet[1][2] = ''
    with pytest.raises(ValueError, match='1 missing'):
        collect(master, digest, worksheet_bytes(), require_complete=True)
    partial = collect(master, digest, worksheet_bytes())
    assert assess(raw, partial, digest)['status'] == 'INCONCLUSIVE'
    report = assess(raw, partial, digest, descriptive=True)
    assert report['status'] == 'DESCRIPTIVE_PARTIAL'
    assert report['missing_observations'] == 1
    assert 'one_sided_alpha' not in report
    assert any(metric['n'] == metric['planned_pairs'] - 1 for metric in report['strata'])
    assert all('status' not in metric and 'interval' not in metric for metric in report['strata'])
