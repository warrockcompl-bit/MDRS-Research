#!/usr/bin/env python3
"""Generate a randomized paired-trial worksheet from a frozen field plan."""
import argparse
import csv
import io
import random
from pathlib import Path

from field_validation import validate_plan


def schedule(plan_bytes, expected_sha256, seed):
    """Return UTF-8 CSV in run order, with an empty response for each pass."""
    plan, _, _, _ = validate_plan(plan_bytes, expected_sha256)
    rng = random.Random(seed)
    baseline, candidate = plan['baseline'], plan['candidate']
    pairs = []
    for stratum in plan['strata']:
        ids = stratum['trial_ids']
        baseline_first = len(ids) // 2
        if len(ids) % 2:
            baseline_first += rng.randrange(2)
        first_choices = [True] * baseline_first + [False] * (len(ids) - baseline_first)
        rng.shuffle(first_choices)
        for trial_id, starts_with_baseline in zip(ids, first_choices):
            configurations = (baseline, candidate) if starts_with_baseline else (candidate, baseline)
            pairs.append((stratum['scenario'], trial_id, stratum['truth'], configurations))
    rng.shuffle(pairs)

    stream = io.StringIO(newline='')
    writer = csv.writer(stream)
    writer.writerow(['scenario', 'trial_id', 'configuration', 'truth', 'response'])
    for scenario, trial_id, truth, configurations in pairs:
        for configuration in configurations:
            writer.writerow([scenario, trial_id, configuration, truth, ''])
    return stream.getvalue().encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    parser.add_argument('--sha256', required=True, help='Separately recorded plan SHA-256')
    parser.add_argument('--seed', required=True, type=int, help='Record before collecting responses')
    parser.add_argument('-o', required=True, type=Path, help='New CSV path')
    args = parser.parse_args()
    try:
        worksheet = schedule(args.plan.read_bytes(), args.sha256, args.seed)
        with args.o.open('xb') as stream:
            stream.write(worksheet)
    except (ValueError, TypeError, OSError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
