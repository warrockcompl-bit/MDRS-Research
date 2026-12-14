import unittest
import numpy as np
from iq_template_fit import fit, example

class TestFit(unittest.TestCase):
    def setUp(self):
        self.x = np.linspace(-4,4,161)
        self.h = np.column_stack([np.exp(-.5*(self.x+.5)**2), np.exp(-.5*(self.x-.5)**2)])
        self.a = np.array([1+.5j,-.3+.8j])
        self.y = self.h@self.a + 3+4j + self.x*(.1-.7j)

    def test_exact(self):
        r = fit(self.y,self.h)
        np.testing.assert_allclose([t['i']+1j*t['q'] for t in r['targets']],self.a,atol=1e-12)
        self.assertTrue(all(not t['phase_certified'] for t in r['targets']))

    def test_bound(self):
        rng = np.random.default_rng(42)
        for _ in range(20):
            e = rng.normal(size=161)+1j*rng.normal(size=161)
            e *= .2/np.linalg.norm(e)
            r = fit(self.y+e,self.h,.2)
            for z,t in zip(self.a,r['targets']):
                est = t['i']+1j*t['q']
                self.assertLessEqual(abs(est-z),t['amplitude_error_bound']+1e-12)
                angle = abs(np.degrees(np.angle(est/z)))
                self.assertLessEqual(angle,t['phase_error_bound_deg']+1e-10)

    def test_coincident(self):
        self.assertEqual(fit(self.y,self.h[:,[0,0]])['status'],'unidentifiable')

    def test_ground_template(self):
        self.assertEqual(fit(self.y,np.ones((161,1)))['status'],'unidentifiable')

    def test_large_error(self):
        self.assertTrue(all(not t['phase_certified'] for t in fit(self.y,self.h,100)['targets']))

    def test_one_target(self):
        r = fit(self.h[:,0]*(2+1j)+self.x,self.h[:,:1],0)
        self.assertAlmostEqual(r['targets'][0]['i'],2)
        self.assertAlmostEqual(r['targets'][0]['q'],1)

    def test_reject_bad_inputs(self):
        for e in (-1,float('nan'),float('inf')):
            with self.assertRaises(ValueError): fit(self.y,self.h,e)
        with self.assertRaises(ValueError): fit(self.y[:5],self.h)
        with self.assertRaises(ValueError): fit(self.y,self.h,max_condition=0)

    def test_condition_gate(self):
        self.assertEqual(fit(self.y,self.h,max_condition=1)['status'],'unidentifiable')

    def test_example(self):
        for row in example()['rows']:
            self.assertLess(row['max_error_joint_fit'],1e-10)
            self.assertGreater(row['max_error_ignoring_ground'],.1)

if __name__ == '__main__': unittest.main()
