#!/usr/bin/env python3
"""Repeat the stock Recovery 2/3 pilot without overwriting earlier sessions."""
import argparse
import json
import re
import secrets
import sqlite3
import uuid
from pathlib import Path

from field_recorder import (RANGE_PLAN_SHA, RANGE_SETTINGS, build_export, create,
                            digest, interactive, range_summary, read)

PREFIX = 'pilot-range-separation-v220'
PLAN = Path(__file__).with_name('field_plan_range_separation_v220.json')
NAME = re.compile(rf'{PREFIX}(?:-[0-9a-f]{{32}})?\.sqlite3')


def inventory(directory):
    """Include original launcher DB and uniquely named repeats; validate every DB."""
    found = []
    for path in sorted(Path(directory).glob(f'{PREFIX}*.sqlite3')):
        if not NAME.fullmatch(path.name):
            continue
        state = read(path)
        if state['plan_sha'] != RANGE_PLAN_SHA:
            raise ValueError(f'Nieprawidlowy plan w {path.name}')
        found.append((path, state))
    return found


def observation_fingerprint(state):
    """Compare keyed observations independently of randomized presentation order.

    Empty sessions do not contain observation evidence. Retain the identity and
    configuration of every recorded trial, so equal responses alone are not a match.
    """
    if not state['responses']:
        return None
    keyed = sorted((state['rows'][i]['scenario'], state['rows'][i]['trial_id'],
                    state['rows'][i]['configuration'], response)
                   for i, response in state['responses'])
    return digest(json.dumps(keyed, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))


def comparison(entries):
    """Show results separately, never pool trials or assert independence."""
    lines = ['X-TERRA PRO: POROWNANIE SESJI (opisowe, bez laczenia prob)',
             'Powtorzenie harmonogramu lub odczytow nie potwierdza niezaleznosci fizycznej.']
    schedules = {}
    observations = {}
    combined = {}
    setups = {}
    for path, state in entries:
        _, report = build_export(state)
        settings = state['settings']
        setup_key = tuple(settings[k] for k in ('baseline', 'candidate', 'common'))
        group = setups.setdefault(setup_key, len(setups) + 1)
        schedule_sha = state['schedule_sha']
        observation_sha = observation_fingerprint(state)
        prior_schedule = schedules.get(schedule_sha)
        prior_observation = observations.get(observation_sha) if observation_sha else None
        lines.extend(['', f'Sesja: {path.name}', f'Seed: {state["seed"]}',
                      f'Grupa zapisanych warunkow: {group}',
                      'Warunki: ' + json.dumps(settings['common'], ensure_ascii=False),
                      'Niezaleznosc i warunki fizyczne: niezweryfikowane.'])
        if len(state['responses']) != len(state['rows']):
            lines.append('UWAGA: sesja nieukonczona; nie porownuj jej sum z pelnym pilotem.')
        if prior_schedule:
            lines.append(f'UWAGA: identyczny harmonogram: {prior_schedule}.')
        if prior_observation:
            lines.append(f'UWAGA: identyczne obserwacje wedlug identyfikatorow prob: {prior_observation}.')
        if observation_sha and (schedule_sha, observation_sha) in combined:
            lines.append('UWAGA: identyczny harmonogram i zapis obserwacji w innej sesji.')
        schedules.setdefault(schedule_sha, path.name)
        if observation_sha:
            observations.setdefault(observation_sha, path.name)
            combined.setdefault((schedule_sha, observation_sha), path.name)
        lines.append(range_summary(report).decode('utf-8').rstrip())
    if not entries:
        lines.append('Brak sesji.')
    else:
        lines.extend(['', f'Liczba grup zapisanych warunkow: {len(setups)}.',
                      'Identyczny opis warunkow nie potwierdza identycznej geometrii ani ustawien fizycznych.'])
        if len(setups) > 1:
            lines.append('UWAGA: rozne zapisane warunki lub etykiety A/B; nie traktuj sesji jako bezposrednio porownywalnych.')
    return '\n'.join(lines) + '\n'


def run(directory, *, input_fn=input, print_fn=print, runner=None):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    entries = inventory(directory)
    unfinished = [p for p, s in entries if len(s['responses']) < len(s['rows'])]
    if len(unfinished) > 1:
        for i, path in enumerate(unfinished, 1):
            print_fn(f'{i}: {path.name}')
        choice = input_fn('Wybierz sesje do wznowienia (numer, q = koniec): ').strip()
        if choice.lower() == 'q':
            return None
        if not choice.isdecimal() or not 1 <= int(choice) <= len(unfinished):
            raise ValueError('Nieprawidlowy numer sesji')
        path = unfinished[int(choice)-1]
    elif unfinished:
        path = unfinished[0]
    else:
        if entries:
            print_fn(f'Zakonczone sesje: {len(entries)}. Poprzednie wyniki pozostaja bez zmian.')
            choice = input_fn('n = nowa sesja, p = porownanie, q = koniec: ').strip().lower()
            if choice == 'p':
                print_fn(comparison(entries))
                return None
            if choice == 'q':
                return None
            if choice != 'n':
                raise ValueError('Wybierz n, p lub q')
        common = input_fn('Wspolne warunki (tryb, Hz, czulosc, cewka, GB, odleglosc graniczna i oba odstepy): ')
        plan = PLAN.read_bytes()
        seeds = {s['seed'] for _, s in entries}
        seed = secrets.randbits(64)
        while seed in seeds:
            seed = secrets.randbits(64)
        path = directory / f'{PREFIX}-{uuid.uuid4().hex}.sqlite3'
        create(path, plan, RANGE_PLAN_SHA, seed, {**RANGE_SETTINGS, 'common': common})
    print_fn('Sesja: ' + path.name)
    return (runner or interactive)(path, input_fn=input_fn, print_fn=print_fn)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--compare', action='store_true', help='Display all session reports without writing new data')
    args = parser.parse_args()
    try:
        if args.compare:
            print(comparison(inventory(args.directory)), end='')
        else:
            run(args.directory)
    except (ValueError, TypeError, KeyError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))
    except (EOFError, KeyboardInterrupt):
        print('\nPrzerwano. Zatwierdzone proby pozostaja w sesji.')


if __name__ == '__main__':
    main()
