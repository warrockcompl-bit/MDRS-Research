import math
import unittest
import numpy as np
from phase_separation_limits import separation, phase_bound, report

class Limits(unittest.TestCase):
    def test_coincident(self):
        self.assertIsNone(separation(0)['noise_std_gain'])
    def test_far(self):
        self.assertAlmostEqual(separation(20)['noise_std_gain'],1)
    def test_gram_numerical(self):
        t=np.linspace(-12,12,24001)
        for d in (.25,.5,1,2,4):
            a=np.exp(-.5*(t-d/2)**2); b=np.exp(-.5*(t+d/2)**2)
            A=np.column_stack([a/np.linalg.norm(a),b/np.linalg.norm(b)])
            G=A.T@A; expected=separation(d)
            self.assertAlmostEqual(G[0,1],expected['correlation'],12)
            self.assertAlmostEqual(np.linalg.cond(G),expected['gram_condition'],9)
            self.assertAlmostEqual(np.sqrt(np.linalg.inv(G)[0,0]),expected['noise_std_gain'],10)
    def test_phase_geometry(self):
        for r in (.1,.5,.8,.99):
            a=np.linspace(0,2*np.pi,200001)
            measured=np.max(np.abs(np.angle(1+r*np.exp(1j*a))))
            self.assertAlmostEqual(np.degrees(measured),phase_bound(r),6)
    def test_phase_unknown(self):
        self.assertIsNone(phase_bound(1)); self.assertIsNone(phase_bound(2))
    def test_invalid(self):
        for f in (phase_bound,separation):
            for x in (-1,float('inf'),float('nan')):
                with self.assertRaises(ValueError): f(x)
    def test_small_spacing(self):
        self.assertTrue(math.isfinite(separation(1e-10)['noise_std_gain']))
    def test_report(self):
        self.assertEqual(report()['evidence'],'analytic_idealized_not_device_measurement')

if __name__=='__main__': unittest.main()
