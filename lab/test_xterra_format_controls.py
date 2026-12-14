import hashlib
import unittest
import test_xterra_update_capture
from xterra_update_capture import review, digest

try:
    import xterra_format_controls as lab
except ModuleNotFoundError as e:
    if e.name not in {'numpy', 'cryptography', 'brotli', 'lz4', 'lz4.frame'}:
        raise
    lab = None


class ObserverTests(unittest.TestCase):
    def test_verified_observer(self):
        cap, refs = test_xterra_update_capture.UpdateCapture().fixture()
        seen = []
        baseline = review(cap, refs)
        observed = review(cap, refs, component_observer=lambda label, blob: seen.append((label, digest(blob))))
        self.assertEqual(observed, baseline)
        self.assertEqual(dict(seen), {r['label']:r['body_sha256'] for r in refs})

    def test_observer_not_called_for_mismatch(self):
        cap, refs = test_xterra_update_capture.UpdateCapture().fixture()
        refs[-1]['body_sha256'] = '0'*64
        seen = []
        with self.assertRaises(ValueError):
            review(cap, refs, component_observer=lambda *v: seen.append(v))
        self.assertEqual(seen, [])


@unittest.skipIf(lab is None, 'Optional lab dependencies missing')
class FormatControlsTests(unittest.TestCase):
    def test_features_whole_window(self):
        data = bytes(range(256))*4
        f = lab.features(data)
        self.assertEqual(f['byte_chi2'], 0)
        self.assertEqual(f['window_chi2_mean'], 0)
        self.assertEqual(f['bit_one_rate'], .5)
        self.assertEqual(f['adjacent_equal_rate'], 0)

    def test_invalid_length(self):
        for data in (b'', b'x'*1025):
            with self.subTest(length=len(data)), self.assertRaises(ValueError):
                lab.features(data)

    def test_constant(self):
        f = lab.features(b'\0'*1024)
        self.assertEqual(f['lag1'], 0)
        self.assertEqual(f['bit_one_rate'], 0)
        self.assertEqual(f['adjacent_equal_rate'], 1)

    def test_center_slice(self):
        b = bytes(range(256))*16
        self.assertEqual(lab.center_slice(b,1024), b[1536:2560])
        with self.assertRaises(ValueError): lab.center_slice(b, len(b))

    def test_control_repeatability_and_lengths(self):
        data = hashlib.shake_256(b'fixture').digest(8192)
        a, b = dict(lab.controls(data, 1024)), dict(lab.controls(data, 1024))
        self.assertEqual(a,b)
        self.assertEqual(set(a),set(lab.FAMILIES))
        self.assertTrue(all(len(v)==1024 for v in a.values()))
        self.assertNotEqual(a['aes_ctr'], a['shake256'])

    def test_leave_one_out(self):
        self.assertEqual(lab.leave_one_out({"a": [{"x":1.}, {"x":2.}, {"x":3.}]}), {"a": [1,0,1]})

    def test_comparison_descriptive(self):
        r = lab.summarize({'x':1.,'y':2.},{'a':[{'x':1.,'y':3.},{'x':2.,'y':4.}]})
        self.assertEqual(r['a']['outside'], ['y'])
        self.assertEqual(r['a']['n'],2)

if __name__ == '__main__': unittest.main()
