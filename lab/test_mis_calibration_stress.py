import json
import unittest
from pathlib import Path
import numpy as np
from mis_calibration_stress import rotated, responses, peaks, SCENARIOS
from mis_sample_benchmark import KERNELS

class StressTests(unittest.TestCase):
    def test_rotation(self):
        np.testing.assert_allclose(rotated([1,0],90),[0,1],atol=1e-15)
        np.testing.assert_allclose(rotated([0,1],-90),[1,0],atol=1e-15)
    def test_rotation_norm(self):
        for d,g in SCENARIOS: self.assertAlmostEqual(np.linalg.norm(rotated([.6,.8],d)),1)
    def test_commutation(self):
        rng=np.random.default_rng(94); z=rng.normal(size=400)+1j*rng.normal(size=400)
        for d,g in SCENARIOS:
            a=rotated([.6,.8],d)*g; projected=z.real*a[0]+z.imag*a[1]
            ref=max(np.abs(np.convolve(projected,k,'valid')).max() for k in KERNELS)
            self.assertAlmostEqual(peaks(responses(z),[.6,.8],[(d,g)])[0],ref,places=12)
    def test_gain(self):
        r=np.array([1+2j,-3+4j]); a=[1,0]
        np.testing.assert_allclose(peaks(r,a,[(0,.5),(0,1),(0,2)]),[1.5,3,6])
    def test_invalid(self):
        for r in (np.array([]),np.array([complex(float('nan'),0)])):
            with self.assertRaises(ValueError): peaks(r,[1,0])
    def test_scenarios_unique(self):
        self.assertEqual(len(SCENARIOS),21); self.assertEqual(len(set(SCENARIOS)),21)
    def test_recorded_baseline(self):
        r=json.loads(Path(__file__).with_name('mis_calibration_v094.json').read_text())
        self.assertEqual(r['evaluations'],1089*21)
        self.assertTrue(r['baseline_matches_v092'])
        b=[x for x in r['scenarios'] if (x['angle_deg'],x['gain'])==(0,1)][0]
        self.assertEqual(b['pooled']['empty'],[6,174]); self.assertEqual(b['pooled']['coins'],[225,225])
if __name__=='__main__':unittest.main()
