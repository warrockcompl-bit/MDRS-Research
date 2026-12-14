import math
import unittest
from ground_tracking_model import simulate, experiment


class GroundTrackingTests(unittest.TestCase):
    def test_step_closed_form(self):
        rate, tau = 200, 0.2
        for i, x in enumerate(simulate([1+2j]*200, rate, tau)):
            self.assertAlmostEqual(abs(x-(1+2j)*math.exp(-i/(rate*tau))), 0, places=12)

    def test_constant_calibrated_ground(self):
        self.assertEqual(simulate([2+3j]*10, 200, 1, 2+3j), [0j]*10)

    def test_ramp_closed_form(self):
        rate, tau = 200, 1
        alpha = -math.expm1(-1/(rate*tau))
        residual = simulate([0.2j*i/rate for i in range(1000)],rate,tau)
        for i,x in enumerate(residual):
            self.assertAlmostEqual(abs(x), 0.2/rate * (1-(1-alpha)**i)/alpha, places=11)

    def test_tradeoff(self):
        rows = [r for r in experiment()['rows'] if r['target_dwell_s']==0.5]
        self.assertEqual(len(rows),3)
        for a,b in zip(rows,rows[1:]):
            self.assertLess(a['mean_target_retention_pct'],b['mean_target_retention_pct'])
            self.assertLess(a['ground_ramp_end_residual'],b['ground_ramp_end_residual'])

    def test_invalid_inputs(self):
        for rate,tau in ((0,1),(200,0),(200,float('nan'))):
            with self.assertRaises(ValueError): simulate([1],rate,tau)
        with self.assertRaises(ValueError): simulate([float('inf')],200,1)
        with self.assertRaises(ValueError): simulate([1],200,1,float('nan'))


if __name__=='__main__': unittest.main()
