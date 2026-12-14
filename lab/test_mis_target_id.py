import unittest
import numpy as np
from mis_target_id import features,fit,predict,confusion,LABELS,evaluate
from mis_sample_benchmark import SOILS
from mis_coin_benchmark import DEPTHS

class TargetIDTest(unittest.TestCase):
    def setUp(self):
        t=np.arange(300); self.z=np.exp(-.5*((t-150)/16)**2)*(.5+1j)
        self.axis=[0,1]
    def test_phase_polarity(self):
        a,p=features(self.z,self.axis); b,q=features(-self.z,self.axis)
        for k in a: np.testing.assert_allclose(a[k],b[k])
        self.assertEqual(p,q)
    def test_phase_gain(self):
        a,p=features(self.z,self.axis); b,q=features(2*self.z,self.axis)
        for k in ('peak_phase','pooled_phase'): np.testing.assert_allclose(a[k],b[k])
        self.assertAlmostEqual(q/p,2)
        self.assertAlmostEqual((b['amplitude']-a['amplitude'])[0],np.log(2))
    def test_offset_and_linear(self):
        a,p=features(self.z,self.axis); b,q=features(self.z+3j+.001*np.arange(300),self.axis)
        for k in a: np.testing.assert_allclose(a[k],b[k],atol=1e-12)
    def test_short(self):
        with self.assertRaises(ValueError):features(self.z[:50],self.axis)
    def test_zero(self):
        with self.assertRaises(ValueError):features(np.zeros(300),self.axis)
    def test_nonfinite(self):
        z=self.z.copy();z[0]=np.nan
        with self.assertRaises(ValueError):features(z,self.axis)
    def test_model(self):
        x=np.eye(4);model=fit(x,LABELS)
        self.assertEqual([predict(row,model) for row in x],list(LABELS))
    def test_missing_class(self):
        with self.assertRaises(ValueError):fit(np.eye(3),LABELS[:3])
    def test_confusion_reject(self):
        r=[{'label':LABELS[0],'predictions':{'amplitude':None}},{'label':LABELS[1],'predictions':{'amplitude':LABELS[2]}}]
        m=confusion(r,'amplitude');self.assertEqual(m[0][4],1);self.assertEqual(m[1][2],1)
    def test_complete_fold_coverage(self):
        rows=[(s,d,l,self.z*(i+1)) for s in SOILS for d in DEPTHS for i,l in enumerate(LABELS)]
        frozen={'folds':{s:{'axis':self.axis,'operating_points':{'0.02':{'limits':{'projected':0}}}} for s in SOILS}}
        r=evaluate(rows,frozen)
        for p,v in r.items():
            self.assertEqual(len(v['records']),36)
            self.assertEqual(len(set(x['index'] for x in v['records'])),36)
            self.assertEqual(np.sum(v['confusion']['amplitude']),36)
            self.assertTrue(all(x['detected'] for x in v['records']))
            self.assertEqual(len(v['folds']),3 if p=='held_soil' else 9)
if __name__=='__main__':unittest.main()
