import json
from pathlib import Path
import unittest
from xterra_shifted_overlap import CONTROL, MAX_IMAGE, overlap

ROOT = Path(__file__).resolve().parent


class ShiftedOverlapTests(unittest.TestCase):
    def test_exact_unaligned_match(self):
        result = overlap(b'aHELLOaaa', b'bbbHELLOb')
        self.assertEqual(result['longest_match'], {'kind': 'EXACT', 'bytes': 5})
        self.assertEqual(result['distinct_shared_windows'], {'4': 2, '5': 1, '6': 0, '7': 0, '8': 0})

    def test_shifted_long_positive(self):
        self.assertEqual(overlap(b'aABCDEFGH1234', b'xxxABCDEFGH1234')['longest_match'], {'kind': 'LOWER_BOUND', 'bytes': 8})

    def test_no_shared_four(self):
        self.assertEqual(overlap(b'aabbcc', b'xxbbzz')['longest_match'], {'kind': 'UPPER_BOUND', 'bytes': 3})

    def test_distinct_not_positions(self):
        self.assertEqual(overlap(b'aaaaaa', b'aaaaaa')['distinct_shared_windows']['4'], 1)

    def test_short_input(self):
        self.assertEqual(overlap(b'ab', b'ab')['longest_match'], {'kind': 'UPPER_BOUND', 'bytes': 2})

    def test_symmetric(self):
        a, b = b'x1234567z', b'yy1234567v'
        self.assertEqual(overlap(a,b), overlap(b,a))

    def test_bounds(self):
        for a,b in [(b'',b'a'),(b'a',b''),(b'a'*(MAX_IMAGE+1),b'a')]:
            with self.subTest(lengths=(len(a),len(b))), self.assertRaises(ValueError):
                overlap(a,b)

    def test_report_reference_binding(self):
        report = json.loads((ROOT/'xterra_shifted_overlap_v212.json').read_text())
        old = json.loads((ROOT/'xterra_update_capture_v191.json').read_text())
        self.assertEqual({x['sha256'] for x in report['captures']}, {x['capture_sha256'] for x in old['captures']})
        refs = {x['label']:x for x in json.loads((ROOT/'xterra_inner_body_v057.json').read_text())['records']}
        for label, data in report['images'].items():
            self.assertEqual(data['sha256'], refs[label]['body_sha256'])
            self.assertEqual(data['bytes'], refs[label]['body_bytes'])
        self.assertEqual(report['control_comparison']['longest_match'], {'kind': 'EXACT', 'bytes': 4})
        self.assertEqual(report['control_comparison']['distinct_shared_windows'], {'4':130,'5':0,'6':0,'7':0,'8':0})
        self.assertTrue(all(report['radio_full_equality_positive_control'].values()))
