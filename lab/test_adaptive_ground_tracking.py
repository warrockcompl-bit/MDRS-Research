import math
import unittest
from adaptive_ground_tracking import track, experiment
from ground_tracking_model import simulate


class AdaptiveGroundTests(unittest.TestCase):
    def test_below_threshold_matches_ema(self):
        samples = [.01j*i for i in range(20)]
        r, flags = track(samples, 200, .2, 1, 1.2)
        self.assertEqual(r, simulate(samples, 200, .2))
        self.assertFalse(any(flags))

    def test_freeze_short_target(self):
        r, flags = track([1j]*100+[0j]*10, 200, .2, .22, 1.2)
        self.assertEqual(r, [1j]*100+[0j]*10)
        self.assertEqual(sum(flags), 100)

    def test_timeout_and_recovery(self):
        r, flags = track([1j]*2000, 200, .2, .22, 1.2)
        self.assertEqual(sum(flags), 240)
        self.assertEqual(r[240], 1j)
        self.assertLess(abs(r[-1]), 1e-8)

    def test_rearms(self):
        _, flags = track([1]*20+[0]*5+[1]*20, 200, .2, .22, .1)
        self.assertEqual(sum(flags), 40)

    def test_input_validation(self):
        for args in ((0,.2,.22,1), (200,0,.22,1), (200,.2,0,1), (200,.2,.22,math.inf)):
            with self.assertRaises(ValueError): track([0], *args)
        with self.assertRaises(ValueError): track([math.nan],200,.2,.22,1)

    def test_experiment(self):
        r=experiment()
        self.assertEqual(len(r['rows']),54)
        self.assertEqual(r,experiment())
        for row in r['rows']:
            self.assertTrue(math.isfinite(row['target_retention_pct']))
            self.assertGreaterEqual(row['blank_freeze_pct'],0)
            self.assertLessEqual(row['blank_freeze_pct'],100)

if __name__ == '__main__': unittest.main()
