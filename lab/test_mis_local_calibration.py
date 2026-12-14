import json
import unittest
from pathlib import Path
import numpy as np
from mis_local_calibration import split, peak, calibrate, N_AXIS, N_LIMIT
from mis_calibration_stress import responses

class LocalCalibrationTests(unittest.TestCase):
    def test_split(self):
        a,b,c=split(list(range(50)),95)
        self.assertEqual((len(a),len(b),len(c)),(12,24,14))
        self.assertEqual(len(set(a)|set(b)|set(c)),50)
        np.testing.assert_array_equal(a,split(list(range(50)),95)[0])
    def test_too_few(self):
        with self.assertRaises(ValueError):split(list(range(36)),95)
    def test_peak(self):
        self.assertEqual(peak(np.array([1+2j,-3+4j]),[1,0]),3)
    def test_equivariance(self):
        rng=np.random.default_rng(95)
        def z():return rng.normal(size=300)+.1j*rng.normal(size=300)
        fit=[z() for _ in range(N_AXIS)];cal=[responses(z()) for _ in range(N_LIMIT)]
        a,l=calibrate(fit,cal);t=1.7*np.exp(.43j);b,m=calibrate(fit,cal,t)
        self.assertAlmostEqual(m,l*abs(t),places=12)
        r=responses(z());self.assertAlmostEqual(peak(r,a)/l,peak(r*t,b)/m,places=12)
    def test_recorded_splits(self):
        r=json.loads(Path(__file__).with_name('mis_local_calibration_v095.json').read_text())
        self.assertEqual(len(r['records']),15)
        for x in r['records']:
            a,b,c=map(set,(x['fit_indices'],x['cal_indices'],x['test_blank_indices']))
            self.assertEqual(len(a),12);self.assertEqual(len(b),24)
            self.assertFalse(a&b or a&c or b&c)
            s=x['scenarios']; self.assertEqual(s['nominal']['metrics']['local'],s['common_shift']['metrics']['local'])
            self.assertEqual(s['nominal']['metrics']['local']['coins'][0],s['nominal']['metrics']['local']['coins'][1])
            self.assertEqual(s['nominal']['metrics']['local']['empty'][1],len(c))
            if x['soil']=='UnCoop':self.assertEqual(s['nominal']['metrics']['local']['empty'][0],0)
if __name__=='__main__':unittest.main()
