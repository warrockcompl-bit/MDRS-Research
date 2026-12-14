#!/usr/bin/env python3
"""Resumable, local paired field pilot; no detector communication."""
import argparse
import csv
import hashlib
import io
import json
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from field_schedule import schedule
from field_validation import (assess, exploratory_plan, historical_exploratory_plan,
                              reject_nonfinite, unique_object, validate_plan)
from classification_bench import RESPONSES

FIELDS = ['scenario', 'trial_id', 'configuration', 'truth', 'response']
CHOICES = {'0': 'none', '1': 'ferrous', '2': 'nonferrous', '3': 'mixed', '4': 'unclassified'}
RANGE_PLAN_SHA = 'dfc5ae21d43e3ac871f9584f5dd943b6509f72f463a945128bae0d13b64f1969'
RANGE_SETTINGS = {'baseline': 'Recovery 2', 'candidate': 'Recovery 3'}
RANGE_SETUP = {
    'blank_control': 'puste miejsce, bez metalu w obszarze ruchu cewki',
    'iron_only': 'sam gwozdz, bez monety',
    'coin_alone_near_limit': 'sama moneta, bez zelaza; ustalona odleglosc graniczna',
    'coin_near_iron_wider_gap': 'moneta i gwozdz; ustalony wiekszy odstep',
    'coin_near_iron_tighter_gap': 'moneta i gwozdz; ustalony mniejszy odstep',
}



def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def load_evidence_json(raw, label):
    """Reject ambiguous JSON, including nested duplicate keys, in stored evidence."""
    try:
        return json.loads(raw, object_pairs_hook=unique_object,
                          parse_constant=reject_nonfinite)
    except ValueError as exc:
        raise ValueError(f"Nieprawidlowy JSON ({label}): {exc}") from exc


def connect(path):
    # Never accidentally create an empty database during resume.
    return sqlite3.connect(Path(path).resolve().as_uri() + '?mode=rw', uri=True)


def create(path, plan, plan_sha, seed, settings):
    validate_plan(plan, plan_sha)
    if set(settings) != {'baseline', 'candidate', 'common'} or not all(
            isinstance(v, str) and v.strip() for v in settings.values()):
        raise ValueError('Opisz oba ustawienia oraz wspolne warunki')
    if settings['baseline'].strip() == settings['candidate'].strip():
        raise ValueError('Ustawienia musza sie roznic')
    if type(seed) is not int:
        raise ValueError('Seed musi byc liczba calkowita')
    raw_schedule = schedule(plan, plan_sha, seed)
    # Exclusive filesystem creation: preserve an existing session.
    path = Path(path)
    with path.open('xb'):
        pass
    with closing(connect(path)) as db, db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE pilot (id INTEGER PRIMARY KEY CHECK(id=1), plan BLOB NOT NULL, plan_sha TEXT NOT NULL, schedule BLOB NOT NULL, schedule_sha TEXT NOT NULL, seed TEXT NOT NULL, settings TEXT NOT NULL)')
        db.execute('CREATE TABLE responses (idx INTEGER PRIMARY KEY CHECK(idx>=0), response TEXT NOT NULL)')
        db.execute('INSERT INTO pilot VALUES(1,?,?,?,?,?,?)', (plan, digest(plan), raw_schedule, digest(raw_schedule), str(seed), json.dumps(settings, ensure_ascii=False)))


def snapshot(db):
    """Validate frozen inputs and a contiguous prefix of committed responses."""
    row = db.execute('SELECT plan,plan_sha,schedule,schedule_sha,seed,settings FROM pilot WHERE id=1').fetchone()
    if row is None:
        raise ValueError('Brak metadanych sesji')
    plan, plan_sha, raw_schedule, schedule_sha, seed, settings_json = row
    parsed, _, expected, _ = validate_plan(plan, plan_sha)
    if digest(raw_schedule) != schedule_sha:
        raise ValueError('Niezgodny skrot harmonogramu')
    # A self-consistent checksum alone does not bind the order to the frozen seed.
    seed_value = int(seed)
    if str(seed_value) != seed or raw_schedule != schedule(plan, plan_sha, seed_value):
        raise ValueError('Harmonogram niezgodny z zapisanym seed lub planem')
    reader = csv.DictReader(io.StringIO(raw_schedule.decode('utf-8'), newline=''), strict=True)
    if reader.fieldnames != FIELDS:
        raise ValueError('Nieprawidlowy harmonogram')
    rows = list(reader)
    if len(rows) != 2 * len(expected):
        raise ValueError('Nieprawidlowa liczba prob')
    configs = {parsed['baseline'], parsed['candidate']}
    seen = set()
    for i in range(0, len(rows), 2):
        a, b = rows[i:i+2]
        key = (a['scenario'], a['trial_id'])
        if key in seen or key not in expected or (b['scenario'], b['trial_id']) != key or {a['configuration'], b['configuration']} != configs or any(None in r or r['truth'] != expected[key] or r['response'] != '' for r in (a, b)):
            raise ValueError('Nieprawidlowa para w harmonogramie')
        seen.add(key)
    responses = db.execute('SELECT idx,response FROM responses ORDER BY idx').fetchall()
    if len(responses) > len(rows) or any(idx != i or response not in RESPONSES for i, (idx, response) in enumerate(responses)):
        raise ValueError('Nieprawidlowy zapis odpowiedzi')
    settings = load_evidence_json(settings_json, "ustawienia sesji")
    if not isinstance(settings, dict) or set(settings) != {'baseline', 'candidate', 'common'} or not all(isinstance(v, str) and v.strip() for v in settings.values()) or settings['baseline'].strip() == settings['candidate'].strip():
        raise ValueError('Nieprawidlowe metadane ustawien')
    return {'plan': plan, 'plan_sha': plan_sha, 'schedule': raw_schedule,
            'schedule_sha': schedule_sha, 'seed': seed_value, 'settings': settings,
            'parsed': parsed, 'rows': rows, 'responses': responses}


def record(path, index, response):
    if response not in RESPONSES:
        raise ValueError('Nieprawidlowa odpowiedz')
    with closing(connect(path)) as db, db:
        db.execute('BEGIN IMMEDIATE')
        state = snapshot(db)
        if index != len(state['responses']) or index >= len(state['rows']):
            raise ValueError('Sesja zmienila sie lub jest zakonczona; uruchom ponownie')
        db.execute('INSERT INTO responses VALUES(?,?)', (index, response))


def read(path):
    with closing(connect(path)) as db, db:
        db.execute('BEGIN')
        return snapshot(db)


def check_session_identity(state, *, plan=None, plan_sha=None, seed=None):
    """Bind explicit resume/export arguments to the already frozen session."""
    if plan is not None and plan != state['plan']:
        raise ValueError('Wskazany plan rozni sie od planu sesji')
    if plan_sha is not None and plan_sha.lower() != state['plan_sha']:
        raise ValueError('Wskazany SHA-256 rozni sie od planu sesji')
    if seed is not None and seed != state['seed']:
        raise ValueError('Wskazany seed rozni sie od seed sesji')


def build_export(state, *, legacy_inference=False):
    """New exploratory reports are descriptive; legacy mode is for verification only."""
    out = io.StringIO(newline='')
    writer = csv.DictWriter(out, fieldnames=FIELDS)
    writer.writeheader()
    for index, response in state['responses']:
        writer.writerow({**state['rows'][index], 'response': response})
    observations = out.getvalue().encode('utf-8')
    descriptive = exploratory_plan(state['plan_sha']) and not legacy_inference
    report = assess(state['plan'], observations, state['plan_sha'], descriptive=descriptive)
    report['pilot_metadata'] = {'seed': state['seed'], 'schedule_sha256': state['schedule_sha'],
                                'settings': state['settings'], 'physical_measurements_verified': False}
    if descriptive:
        report['pilot_metadata']['assessment_mode'] = 'DESCRIPTIVE_ONLY'
    return observations, report


def range_summary(report):
    """Deterministic human-readable view of the exact range pilot's paired counts.

    This is derived evidence, not a qualification decision or proof of actual setup.
    """
    if report['plan_sha256'] != RANGE_PLAN_SHA or report.get('claim') != 'DESCRIPTIVE_ONLY':
        raise ValueError('Nieprawidlowy raport pilota zasieg/separacja')
    settings = report['pilot_metadata']['settings']
    lines = ['X-TERRA PRO: ZASIEG I SEPARACJA — RAPORT OPISOWY',
             f"Zapisane obserwacje: {report['observations']}/{2 * report['planned_pairs']}",
             f"Pary kompletne: {report['observations'] // 2}/{report['planned_pairs']}",
             f"A: {json.dumps(settings['baseline'], ensure_ascii=False)}; B: {json.dumps(settings['candidate'], ensure_ascii=False)}"]
    if any(settings[k].strip() != v for k, v in RANGE_SETTINGS.items()):
        lines.append('UWAGA: zapisane etykiety A/B nie odpowiadaja standardowemu Recovery 2/3; sprawdz rzeczywiste ustawienia.')
    if report['observations'] % 2:
        lines.append('Jedna niepelna para: nie uwzgledniono jej w porownaniu.')
    lines.extend(['', 'Warunek / metryka | A | B | roznica B-A | tylko A | tylko B'])
    metrics = {'signal': 'dowolny sygnal', 'dig_candidate': 'sygnal kolorowy/mieszany'}
    for e in report['strata']:
        n = e['n']
        delta = e['candidate_count'] - e['baseline_count']
        counts = (f"{e['baseline_count']}/{n} | {e['candidate_count']}/{n} | {delta:+d} | {e['only_baseline']} | {e['only_candidate']}"
                  if n else 'brak par | brak par | — | — | —')
        lines.append(f"{RANGE_SETUP[e['scenario']]} / {metrics[e['metric']]} | {counts}")
    lines.extend(['', 'Interpretacja: w pustym miejscu mniej sygnalow jest korzystne; przy samym zelazie mniej sygnalow kolorowych/mieszanych jest korzystne.',
                  'Przy monecie wiecej sygnalow kolorowych/mieszanych moze byc korzystne. Wynik przy samej monecie ocenia sie oddzielnie od obu odstepow moneta–zelazo.',
                  'Cztery pary na warunek: wynik eksploracyjny, bez kwalifikacji poprawy ani pomiaru glebokosci. Ustawien i pomiarow fizycznych nie zweryfikowano.'])
    return ('\n'.join(lines) + '\n').encode('utf-8')


def export(path):
    state = read(path)
    observations, report = build_export(state)
    directory = Path(tempfile.mkdtemp(prefix='pilot-export-', dir=Path(path).resolve().parent))
    (directory / 'plan.json').write_bytes(state['plan'])
    (directory / 'schedule.csv').write_bytes(state['schedule'])
    (directory / 'observations.csv').write_bytes(observations)
    (directory / 'result.json').write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)+'\n', encoding='utf-8')
    if state['plan_sha'] == RANGE_PLAN_SHA:
        (directory / 'summary.txt').write_bytes(range_summary(report))
    return directory, report


def verify_export(directory, expected_plan_sha, *, expected_seed=None):
    """Offline consistency check against a separately supplied plan digest.

    No claim of authenticity or physical observation is made; coherent replacement
    of every file is not detectable without independently recorded evidence.
    """
    directory = Path(directory)
    plan = (directory / 'plan.json').read_bytes()
    parsed, plan_sha, _, _ = validate_plan(plan, expected_plan_sha)
    frozen = (directory / 'schedule.csv').read_bytes()
    observations = (directory / 'observations.csv').read_bytes()
    reported = load_evidence_json((directory / 'result.json').read_text(encoding='utf-8'),
                                  'wynik eksportu')
    if not isinstance(reported, dict) or not isinstance(reported.get('pilot_metadata'), dict):
        raise ValueError('Nieprawidlowy wynik lub metadane eksportu')
    meta = reported['pilot_metadata']
    seed = meta['seed']
    if type(seed) is not int or (expected_seed is not None and seed != expected_seed):
        raise ValueError('Niezgodny seed eksportu')
    if frozen != schedule(plan, plan_sha, seed):
        raise ValueError('Harmonogram eksportu niezgodny z planem i seed')
    settings = meta['settings']
    if (not isinstance(settings, dict) or set(settings) != {'baseline', 'candidate', 'common'}
            or not all(isinstance(v, str) and v.strip() for v in settings.values())
            or settings['baseline'].strip() == settings['candidate'].strip()):
        raise ValueError('Nieprawidlowe metadane ustawien eksportu')
    rows = list(csv.DictReader(io.StringIO(frozen.decode('utf-8'), newline=''), strict=True))
    reader = csv.DictReader(io.StringIO(observations.decode('utf-8'), newline=''), strict=True)
    if reader.fieldnames != FIELDS:
        raise ValueError('Nieprawidlowe kolumny eksportu')
    responses = []
    for i, row in enumerate(reader):
        if (i >= len(rows) or None in row or row.get('response') not in RESPONSES
                or any(row.get(k) != rows[i][k] for k in FIELDS if k != 'response')):
            raise ValueError('Obserwacje nie stanowia zapisanego prefiksu harmonogramu')
        responses.append((i, row['response']))
    # Pre-v219 exports lack the mode marker. Reproduce exactly for compatibility;
    # this verifies historical bytes, not an inferential claim for a short pilot.
    legacy = historical_exploratory_plan(plan_sha) and 'assessment_mode' not in meta
    reproduced, report = build_export({'plan': plan, 'plan_sha': plan_sha,
        'schedule_sha': digest(frozen), 'seed': seed, 'settings': settings,
        'parsed': parsed, 'rows': rows, 'responses': responses}, legacy_inference=legacy)
    if (reproduced != observations or json.dumps(report, sort_keys=True, allow_nan=False)
            != json.dumps(reported, sort_keys=True, allow_nan=False)):
        raise ValueError('Niezgodny wynik lub bajty eksportu')
    # v220–v222 exports have no summary; keep verifying them unchanged.
    # When a derived summary is supplied, check its exact regenerated bytes.
    summary = directory / 'summary.txt'
    if plan_sha == RANGE_PLAN_SHA and summary.exists() and summary.read_bytes() != range_summary(report):
        raise ValueError('Niezgodne podsumowanie eksportu')
    return report


def interactive(path, input_fn=input, print_fn=print):
    labels = {'blank': 'puste miejsce', 'ferrous': 'samo zelazo', 'nonferrous': 'moneta obok zelaza'}
    state = read(path)
    print_fn('Ustawienia wspolne: ' + state['settings']['common'])
    range_pilot = state['plan_sha'] == RANGE_PLAN_SHA
    if range_pilot:
        if any(state['settings'][k].strip() != v for k, v in RANGE_SETTINGS.items()):
            print_fn('UWAGA: zapisane etykiety A/B nie odpowiadaja standardowemu Recovery 2/3; sprawdz ustawienia.')
        print_fn('Pilot zasieg/separacja: odlacz USB detektora. Uzywaj wymiarow ustalonych przed proba.')
    if len(state['responses']) % 2:
        print_fn('WZNOWIENIE W POLOWIE PARY: odtworz dokladnie to samo ulozenie; nie zmieniaj geometrii.')
    while True:
        state = read(path)
        i = len(state['responses'])
        if i == len(state['rows']):
            break
        row = state['rows'][i]
        role = 'baseline' if row['configuration'] == state['parsed']['baseline'] else 'candidate'
        setup = RANGE_SETUP[row['scenario']] if range_pilot else labels[row['truth']]
        print_fn(f"Proba {i+1}/{len(state['rows'])} | para {i//2+1} ({i%2+1}/2) | {row['trial_id']} | {row['scenario']} ({setup})")
        if range_pilot:
            print_fn('Przygotuj nowe ulozenie wg warunku.' if i % 2 == 0 else
                     'Zachowaj dokladnie to samo ulozenie z pierwszej proby pary.')
        print_fn('Ustaw: ' + state['settings'][role])
        try:
            answer = input_fn('0 brak, 1 zelazo, 2 kolor, 3 mieszany, 4 nieokreslony, q zakoncz: ').strip().lower()
        except (EOFError, KeyboardInterrupt):
            break
        if answer == 'q':
            break
        if answer not in CHOICES:
            print_fn('Nie zapisano: wybierz 0-4 lub q.')
            continue
        record(path, i, CHOICES[answer])
        print_fn('Zapisano.')
    directory, report = export(path)
    print_fn(f"Zapisano {report['observations']}/{2*report['planned_pairs']} obserwacji; {report['status']}.\nEksport: {directory}")
    if range_pilot:
        print_fn(f"Czytelny raport: {directory / 'summary.txt'}")
    return directory, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--session', type=Path, default=Path(__file__).resolve().with_name('pilot-v187.sqlite3'))
    parser.add_argument('--plan', type=Path, help='Plan; on resume, must match the frozen session')
    parser.add_argument('--sha256', help='Optional previously recorded digest of the plan')
    parser.add_argument('--seed', type=int, help='Seed; on resume, must match the frozen session')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--export-only', action='store_true')
    mode.add_argument('--verify-export', type=Path, help='Verify an existing export; requires --sha256')
    args = parser.parse_args()
    try:
        if args.verify_export is not None:
            if args.sha256 is None:
                raise ValueError('--verify-export wymaga --sha256')
            if args.plan is not None and args.plan.read_bytes() != (args.verify_export / 'plan.json').read_bytes():
                raise ValueError('Wskazany plan rozni sie od planu eksportu')
            report = verify_export(args.verify_export, args.sha256, expected_seed=args.seed)
            print(f"PASS: spojnosc eksportu; {report['observations']} obserwacji; pomiar fizyczny niezweryfikowany")
            if historical_exploratory_plan(report['plan_sha256']) and 'assessment_mode' not in report['pilot_metadata']:
                print('UWAGA: historyczny raport pilota nie jest kwalifikacja poprawy; wyeksportuj ponownie z sesji lub uzyj field_validation.py --descriptive.')
            return
        explicit_plan = args.plan.read_bytes() if args.plan is not None else None
        if args.session.exists() or args.export_only:
            check_session_identity(read(args.session), plan=explicit_plan, plan_sha=args.sha256, seed=args.seed)
        if args.export_only:
            folder, report = export(args.session)
            print(f"{report['status']}: {folder}")
            return
        if not args.session.exists():
            plan = explicit_plan if explicit_plan is not None else Path(__file__).resolve().with_name('field_plan_example_v120.json').read_bytes()
            plan_sha = args.sha256 or digest(plan)
            validate_plan(plan, plan_sha)
            print('Nowa sesja pilota: 2 ustawienia, te same warunki i ulozenie w kazdej parze.')
            if digest(plan) == RANGE_PLAN_SHA:
                print('Ustawienia planu: A = Recovery 2, B = Recovery 3. Odlacz USB detektora.')
                settings = {**RANGE_SETTINGS, 'common': input(
                    'Wspolne warunki (tryb, Hz, czulosc, cewka, GB, odleglosc graniczna i oba odstepy): ')}
            else:
                settings = {'baseline': input('A - ustawienie (np. Recovery 1): '),
                            'candidate': input('B - ustawienie (np. Recovery 3): '),
                            'common': input('Wspolne warunki (tryb, Hz, czulosc, cewka, GB, geometria): ')}
            create(args.session, plan, plan_sha, args.seed if args.seed is not None else 186, settings)
        interactive(args.session)
    except (ValueError, TypeError, KeyError, AttributeError, OSError, sqlite3.Error, csv.Error, EOFError) as exc:
        parser.error(str(exc))
    except KeyboardInterrupt:
        print('\nPrzerwano. Zatwierdzone proby pozostaja w sesji.')


if __name__ == '__main__':
    main()
