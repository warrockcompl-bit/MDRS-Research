import csv
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from field_schedule import schedule
from field_validation import assess, validate_plan
from test_field_validation import fixture


EXAMPLE = Path(__file__).with_name('field_plan_example_v120.json')


def read_rows(worksheet):
    return list(csv.DictReader(io.StringIO(worksheet.decode('utf-8'), newline='')))


class FieldScheduleTest(unittest.TestCase):
    def test_example_has_complete_balanced_adjacent_pairs(self):
        raw = EXAMPLE.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        plan, _, expected, _ = validate_plan(raw, digest)
        first = schedule(raw, digest, 186)
        self.assertEqual(first, schedule(raw, digest, 186))
        self.assertNotEqual(first, schedule(raw, digest, 187))
        rows = read_rows(first)
        self.assertEqual(len(rows), 2 * len(expected))
        seen = {}
        starts = Counter()
        for a, b in zip(rows[::2], rows[1::2]):
            key = (a['scenario'], a['trial_id'])
            self.assertNotIn(key, seen)
            self.assertEqual(key, (b['scenario'], b['trial_id']))
            self.assertEqual(a['truth'], b['truth'])
            self.assertEqual({a['configuration'], b['configuration']},
                             {plan['baseline'], plan['candidate']})
            self.assertEqual((a['response'], b['response']), ('', ''))
            seen[key] = a['truth']
            starts[a['scenario'], a['configuration']] += 1
        self.assertEqual(seen, expected)
        self.assertEqual(set(starts.values()), {10})

    def test_odd_strata_and_existing_assessor(self):
        original, observations, _ = fixture(5)
        plan = json.loads(original)
        plan['baseline'] = 'Fabryczne, „A”'
        raw = json.dumps(plan).encode()
        digest = hashlib.sha256(raw).hexdigest()
        reference = assess(raw, observations.replace(',A,', ',"Fabryczne, „A”",'), digest)
        for seed in range(5):
            with self.subTest(seed=seed):
                rows = read_rows(schedule(raw, digest, seed))
                starts = Counter((r['truth'], r['configuration']) for r in rows[::2])
                self.assertEqual(len(starts), 6)
                self.assertTrue(all(count in (2, 3) for count in starts.values()))
                stream = io.StringIO(newline='')
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                for row in rows:
                    row['response'] = 'none' if row['truth'] == 'blank' else row['truth']
                    writer.writerow(row)
                result = assess(raw, stream.getvalue().encode(), digest)
                for key in ('status', 'strata', 'missing_observations', 'observations'):
                    self.assertEqual(result[key], reference[key])

    def test_cli_rejects_bad_digest_and_preserves_existing_output(self):
        raw = EXAMPLE.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
            output = Path(temp) / 'trials.csv'
            command = [sys.executable, str(EXAMPLE.with_name('field_schedule.py')),
                       str(EXAMPLE), '--seed', '186', '-o', str(output), '--sha256']
            failed = subprocess.run(command + ['0' * 64], capture_output=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn(b'Plan digest mismatch', failed.stderr)
            self.assertFalse(output.exists())
            subprocess.run(command + [digest], check=True, capture_output=True)
            expected = schedule(raw, digest, 186)
            self.assertEqual(output.read_bytes(), expected)
            command[command.index('--seed') + 1] = '187'
            failed = subprocess.run(command + [digest], capture_output=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertEqual(output.read_bytes(), expected)


if __name__ == '__main__':
    unittest.main()
