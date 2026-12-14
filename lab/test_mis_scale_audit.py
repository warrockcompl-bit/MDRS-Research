import json,unittest
from pathlib import Path
import numpy as np
from mis_scale_audit import fit_scale, envelope, decision, bounds, FACTORS

class ScaleAuditTests(unittest.TestCase):
    def test_fit(self):
        np.testing.assert_array_equal(fit_scale([[1,2,3],[3,4,5],[100,100,100]]),[3,4,5])
    def test_fit_invalid(self):
        for x in ([],[[0,1,2]],[[1,2,float('nan')]],[[1,2]]):
            with self.assertRaises(ValueError):fit_scale(x)
    def test_causal(self):
        z=np.random.default_rng(1).normal(size=500).astype(complex); y=z.copy();y[300:]+=20
        np.testing.assert_array_equal(envelope(z,[1,0])[:,:300],envelope(y,[1,0])[:,:300])
    def test_startup(self):
        r=envelope(np.arange(200).astype(complex),[1,0])
        for j,w in enumerate((49,97,193)):self.assertFalse(r[j,:w-1].any())
    def test_threshold(self):
        r=np.array([[0,1,2],[0,0,0],[0,0,0]])
        self.assertEqual(decision(r,[1,1,1],1),2); self.assertIsNone(decision(r,[2,1,1],1))
    def test_gain_invariance(self):
        r=np.random.default_rng(2).uniform(size=(3,200)); s=np.array([1.,2.,3.]);g=np.array([2.,3.,4.])
        self.assertEqual(decision(r,s,.8),decision(r*g[:,None],s*g,.8))
    def test_bounds_zero(self):
        self.assertAlmostEqual(bounds(0,50)['upper95_one_sided'],1-.05**(1/50));self.assertEqual(bounds(50,50)['upper95_one_sided'],1.)
    def test_invalid_counts(self):
        for k,n in ((-1,5),(6,5),(0,0)):
            with self.assertRaises(ValueError):bounds(k,n)
    def test_saved_results(self):
        r=json.loads(Path(__file__).with_name('mis_scale_v112.json').read_text());self.assertEqual(r['sweeps'],1089)
        for name,counts in r['pooled'].items():
            for group,(k,n) in counts.items():
                p=r['paired'][name][group];self.assertEqual(sum(p.values()),n);self.assertEqual(p['both']+p['gained'],k);self.assertEqual(p['both']+p['lost'],r['pooled']['frozen_x1'][group][0]);self.assertEqual(sum(v['counts'][name][group][0] for v in r['folds'].values()),k)
        self.assertEqual(r['pooled']['frozen_x1']['empty'],[6,174]);self.assertEqual(r['pooled']['normalized']['empty'],[10,174])
    def test_monotone_thresholds(self):
        r=json.loads(Path(__file__).with_name('mis_scale_v112.json').read_text())
        for g in r['pooled']['frozen_x1']:
            k=[r['pooled'][f'frozen_x{m:g}'][g][0] for m in FACTORS];self.assertEqual(k,sorted(k,reverse=True))
if __name__=='__main__':unittest.main()
