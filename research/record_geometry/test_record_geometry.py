import unittest
from record_geometry import analyze, encoded_size, inverse_partial, inverse_binary, read_inputs
from pathlib import Path
import tempfile


class RecordGeometryTests(unittest.TestCase):
    def test_exact_input(self):
        r = analyze({'CPUAPP': 967696, 'CPUNET': 263184})
        self.assertEqual(r['full_record_positive_overhead_pairs'], [])
        self.assertEqual(r['partial_models'], 264)
        self.assertEqual(r['partial_positive_overhead_models'], 255)
        self.assertEqual(r['positive_overhead_full_app_models'], 0)
        self.assertEqual(r['documented_erase_page_2048_max_overhead_if_net_full'], 8)

    def test_positive_full_record_control(self):
        # Same fixed framing, whole 2048-byte payload records and 8-byte overhead.
        a, n = encoded_size(4096, 2048, 8, 16), encoded_size(2048, 2048, 8, 16)
        self.assertIn((2048, 8), analyze({'CPUAPP': a, 'CPUNET': n})['full_record_positive_overhead_pairs'])

    def test_partial_and_full_examples(self):
        for p, t, h, a in [(2048, 0, 1040, 966656), (2048, 8, 16, 963912), (4096, 16, 16, 963904)]:
            self.assertEqual(encoded_size(a, p, t, h), 967696)
            self.assertEqual(encoded_size(262144, p, t, h), 263184)

    def test_inverse_exhaustive_small_model(self):
        for p in (4, 8, 16):
            for t in (0, 1, 3):
                for h in (0, 2):
                    for w in range(90):
                        matches = [n for n in range(91) if encoded_size(n, p, t, h) == w]
                        expected = matches[0] if matches else None
                        self.assertEqual(inverse_partial(w, p, t, h), expected)
                        self.assertEqual(inverse_binary(w, p, t, h, 90), expected)

    def test_mutated_archive_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'bad.zip'
            f.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'archive SHA-256'):
                read_inputs(f)


if __name__ == '__main__':
    unittest.main()
