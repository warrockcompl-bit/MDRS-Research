import math
import unittest
from robust_ground_tracking import robust_track, experiment, SEEDS, MODES


class RobustGroundTests(unittest.TestCase):
    def test_quiet(self):
        r, f = robust_track([0j]*400)
        self.assertEqual(r, [0j]*400)
        self.assertFalse(any(f))

    def test_causality(self):
        x = [0j]*150 + [1+0j]*250 + [0j]*100
        r, f = robust_track(x)
        self.assertEqual(robust_track(x[:233]), (r[:233], f[:233]))

    def test_timeout(self):
        r, f = robust_track([0j]*200 + [1+0j]*2000)
        self.assertEqual(sum(f), 240)
        self.assertLess(abs(r[-1]), 1e-8)

    def test_phase_rotation(self):
        x = [0j]*200 + [1+0j]*180 + [0j]*200
        a, af = robust_track(x, ground_axis=1j)
        b, bf = robust_track([v*1j for v in x], ground_axis=-1)
        self.assertEqual(af, bf)
        self.assertEqual([v*1j for v in a], b)

    def test_rearm(self):
        _, f = robust_track([0j]*200 + [1+0j]*800 + [0j]*800 + [1+0j]*100)
        self.assertTrue(any(f[-100:]))

    def test_invalid(self):
        for rate in (0, -1, math.inf, math.nan):
            with self.assertRaises(ValueError): robust_track([], rate)
        for axis in (0, complex(math.nan, 0)):
            with self.assertRaises(ValueError): robust_track([], ground_axis=axis)
        with self.assertRaises(ValueError): robust_track([complex(math.nan, 0)])

    def test_experiment_matrix(self):
        report = experiment()
        self.assertEqual(len(report['rows']), len(SEEDS)*3*3*3*2*len(MODES))
        self.assertEqual(len({(r['seed'],r['step'],r['noise'],r['mode'],r['amplitude'],r['phase'],r['dwell']) for r in report['rows']}), len(report['rows']))
        for r in report['rows']:
            self.assertTrue(math.isfinite(r['retention_pct']))
            self.assertTrue(0 <= r['blank_freeze_pct'] <= 100)
        self.assertNotIn(451, SEEDS)


if __name__ == '__main__': unittest.main()
