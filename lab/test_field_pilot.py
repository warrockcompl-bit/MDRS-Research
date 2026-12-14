import csv
import hashlib
import io
import json
import unittest
from pathlib import Path

from field_pilot import collect, prepare
from field_schedule import schedule
from field_validation import assess


PLAN = Path(__file__).with_name('field_plan_recovery_pilot_v187.json').read_bytes()
DIGEST = hashlib.sha256(PLAN).hexdigest()


def decode_rows(data):
    return list(csv.reader(io.StringIO(data.decode('utf-8-sig'), newline='')))


def encode_rows(rows):
    stream = io.StringIO(newline='')
    csv.writer(stream).writerows(rows)
    return stream.getvalue().encode('utf-8-sig')


class FieldPilotTest(unittest.TestCase):
    def setUp(self):
        self.master = schedule(PLAN, DIGEST, 187)
        self.worksheet = prepare(self.master, DIGEST)
        self.operator_rows = decode_rows(self.worksheet)

    def test_operator_sheet_contains_no_target_information(self):
        columns, *rows = self.operator_rows
        self.assertEqual(columns, ['run', 'configuration', 'response'])
        self.assertEqual(len(rows), 120)
        self.assertEqual(len({row[0] for row in rows}), 120)
        self.assertEqual({row[1] for row in rows}, {'A_RS2', 'B_RS3'})
        self.assertTrue(all(row[2] == '' for row in rows))
        for secret in (b'blank', b'iron_only', b'coin_near_iron', b'trial_id', b'truth'):
            self.assertNotIn(secret, self.worksheet)

    def test_round_trip_maps_each_response_to_the_original_run(self):
        expected = decode_rows(self.master)
        for index, (entry, original) in enumerate(zip(self.operator_rows[1:], expected[1:], strict=True)):
            response = ('none', 'mixed', 'ferrous', 'nonferrous', 'unclassified')[index % 5]
            entry[2] = original[4] = response
        observations = collect(self.master, DIGEST, encode_rows(self.operator_rows))
        self.assertEqual(decode_rows(observations), expected)
        result = assess(PLAN, observations, DIGEST)
        self.assertEqual((result['planned_pairs'], result['observations'], result['missing_observations']),
                         (60, 120, 0))

    def test_empty_pass_is_distinct_from_no_signal(self):
        self.operator_rows[2][2] = 'none'
        observations = collect(self.master, DIGEST, encode_rows(self.operator_rows))
        self.assertEqual(decode_rows(observations)[1][-1], 'none')
        result = assess(PLAN, observations, DIGEST)
        self.assertEqual((result['observations'], result['missing_observations'], result['status']),
                         (1, 119, 'INCONCLUSIVE'))
        self.assertEqual(assess(PLAN, collect(self.master, DIGEST, self.worksheet), DIGEST)['observations'], 0)

    def test_rejects_another_schedule_and_edited_row_identity(self):
        other_master = schedule(PLAN, DIGEST, 188)
        with self.assertRaisesRegex(ValueError, 'out of order'):
            collect(self.master, DIGEST, prepare(other_master, DIGEST))
        header, first, second, *rest = self.operator_rows
        variants = {
            'reordered': [header, second, first, *rest],
            'duplicate': [header, first, first, *rest],
            'deleted': [header, second, *rest],
            'wrong configuration': [header, [first[0], 'Other', ''], second, *rest],
            'extra column': [header, first + ['extra'], second, *rest],
            'extra row': [header, first, second, *rest, second],
        }
        for label, rows in variants.items():
            with self.subTest(label=label), self.assertRaises(ValueError):
                collect(self.master, DIGEST, encode_rows(rows))

    def test_rejects_sheet_from_another_plan_with_identical_schedule(self):
        edited_plan = json.loads(PLAN)
        edited_plan['strata'][0]['limit'] = 0.1
        edited = json.dumps(edited_plan).encode('utf-8')
        edited_digest = hashlib.sha256(edited).hexdigest()
        edited_master = schedule(edited, edited_digest, 187)
        self.assertEqual(edited_master, self.master)
        with self.assertRaisesRegex(ValueError, 'out of order'):
            collect(edited_master, edited_digest, self.worksheet)

    def test_rejects_invalid_response_and_localized_delimiter(self):
        self.operator_rows[1][2] = '0'
        with self.assertRaisesRegex(ValueError, 'Invalid response at operator row 1'):
            collect(self.master, DIGEST, encode_rows(self.operator_rows))
        with self.assertRaisesRegex(ValueError, 'comma-separated'):
            collect(self.master, DIGEST, self.worksheet.replace(b',', b';'))
