#!/usr/bin/env python3
"""Prepare a blind operator CSV and reconcile its responses with the frozen plan."""
import argparse
import csv
import hashlib
import io
from pathlib import Path

from classification_bench import RESPONSES
from field_schedule import schedule


OPERATOR_COLUMNS = ('run', 'configuration', 'response')


def operator_ids(master, plan_sha256, run_count):
    schedule_id = hashlib.sha256(bytes.fromhex(plan_sha256) + master).hexdigest()[:16]
    return [f'{schedule_id}-{number:03d}' for number in range(1, run_count + 1)]


def master_rows(master):
    return list(csv.DictReader(io.StringIO(master.decode('utf-8'), newline='')))


def prepare(master, plan_sha256):
    rows = master_rows(master)
    stream = io.StringIO(newline='')
    writer = csv.writer(stream)
    writer.writerow(OPERATOR_COLUMNS)
    for run, row in zip(operator_ids(master, plan_sha256, len(rows)), rows, strict=True):
        writer.writerow((run, row['configuration'], ''))
    return stream.getvalue().encode('utf-8-sig')


def collect(master, plan_sha256, worksheet, *, require_complete=False):
    rows = master_rows(master)
    reader = csv.reader(io.StringIO(worksheet.decode('utf-8-sig'), newline=''), strict=True)
    if next(reader, None) != list(OPERATOR_COLUMNS):
        raise ValueError('Expected comma-separated run,configuration,response columns in that order')

    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
    writer.writeheader()
    ids = operator_ids(master, plan_sha256, len(rows))
    missing = 0
    for number, (run, row) in enumerate(zip(ids, rows, strict=True), 1):
        entry = next(reader, None)
        if entry is None or len(entry) != 3 or entry[:2] != [run, row['configuration']]:
            raise ValueError(f'Operator row {number} is missing, malformed or out of order for this schedule')
        response = entry[2]
        if response == '':
            missing += 1
            continue
        if response not in RESPONSES:
            raise ValueError(f'Invalid response at operator row {number}: {response!r}')
        row['response'] = response
        writer.writerow(row)
    if next(reader, None) is not None:
        raise ValueError('Unexpected rows after the end of the schedule')
    if require_complete and missing:
        raise ValueError(f'Worksheet is incomplete: {missing} missing responses')
    return stream.getvalue().encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for command in ('prepare', 'collect'):
        cli = commands.add_parser(command)
        cli.add_argument('plan', type=Path)
        if command == 'collect':
            cli.add_argument('worksheet', type=Path, help='Completed or partial operator CSV')
            cli.add_argument('--require-complete', action='store_true',
                             help='Reject missing responses before writing the unblinded CSV')
        cli.add_argument('--sha256', required=True, help='Separately recorded plan SHA-256')
        cli.add_argument('--seed', required=True, type=int, help='Same recorded seed as the master schedule')
        cli.add_argument('-o', required=True, type=Path, help='New CSV path')
    args = parser.parse_args()
    try:
        master = schedule(args.plan.read_bytes(), args.sha256, args.seed)
        if args.command == 'prepare':
            output = prepare(master, args.sha256)
        else:
            output = collect(master, args.sha256, args.worksheet.read_bytes(),
                             require_complete=args.require_complete)
        with args.o.open('xb') as stream:
            stream.write(output)
    except (ValueError, TypeError, OSError, RecursionError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
