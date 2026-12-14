import json
import unittest
from pathlib import Path
import numpy as np
from mis_calibration_refresh import summary, refresh, transformed, signature
from mis_local_calibration import peak

class RefreshTests(unittest.TestCase):
    def setUp(self):
        rng=np.random.default_rng(96)
        self.z=[.01*rng.normal(size=300)+1j*rng.normal(size=300) for _ in range(3)]
        self.a=np.array([1.,0.]); self.l=2.
    def test_exact_scalar_shift(self):
        ref=summary(self.z,self.a)
        for t in (1.2*np.exp(.02j),.8*np.exp(-.02j)):
            a,l=refresh(self.a,self.l,ref,[z*t for z in self.z]); b,m=transformed(self.a,self.l,t)
            np.testing.assert_allclose(a,b,atol=1e-12); self.assertAlmostEqual(l,m,places=12)
    def test_no_shift(self):
        a,l=refresh(self.a,self.l,summary(self.z,self.a),self.z)
        np.testing.assert_array_equal(a,self.a);self.assertEqual(l,self.l)
    def test_median_repeated_reference(self):
        z=self.z[0]; ref=summary([z,z,z],self.a)
        a,l=refresh(self.a,self.l,ref,[z,z,100*self.z[1]*np.exp(.4j)])
        np.testing.assert_allclose(a,self.a,atol=1e-12);self.assertAlmostEqual(l,self.l)
    def test_invalid_reference(self):
        with self.assertRaises(ValueError):signature(np.zeros(300),self.a)
        with self.assertRaises(ValueError):summary([],self.a)
    def test_oracle_score(self):
        t=1.2*np.exp(.1j);a,l=transformed(self.a,self.l,t)
        self.assertAlmostEqual(peak(self.z[0]*t,a)/l,peak(self.z[0],self.a)/self.l)
    def test_replay_partitions(self):
        r=json.loads(Path(__file__).with_name('mis_calibration_refresh_v096.json').read_text())
        self.assertEqual(len(r['records']),15)
        for x in r['records']:
            sets=[set(x[k]) for k in ('fit','cal','refresh','test')]
            self.assertEqual(len(sets[2]),3)
            self.assertEqual(sum(map(len,sets)),len(set.union(*sets)))
            self.assertNotIn(x['contaminant'],set.union(*sets))
            n=x['scenarios']['nominal']['metrics']
            for s in x['scenarios'].values():
                for m in ('oracle','refresh_clean','refresh_contaminated'):
                    self.assertEqual(s['metrics'][m],n[m])
                for m in s['metrics'].values(): self.assertEqual(m['empty'][1],len(sets[3]))
            self.assertEqual(n['oracle'],n['frozen'])
if __name__=='__main__':unittest.main()
