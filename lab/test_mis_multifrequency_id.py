import unittest
import numpy as np
from mis_multifrequency_id import features, confidence, evaluate, summarize, MODES, MARGIN
from mis_target_id import features as old_features, fit, LABELS
from mis_sample_benchmark import SOILS
from mis_coin_benchmark import DEPTHS

class MultiFrequencyTest(unittest.TestCase):
    def setUp(self):
        t=np.arange(300); self.z=np.exp(-.5*((t-150)/16)**2)[:,None]*np.exp(1j*np.arange(1,6)*.2)[None,:]; self.axis=[0,1]
    def test_single_matches(self):
        f,p=features(self.z,self.axis); old,q=old_features(self.z[:,0],self.axis)
        np.testing.assert_allclose(f['single'],old['peak_phase'],atol=1e-12); self.assertAlmostEqual(p,q)
    def test_dimensions(self):
        f,_=features(self.z,self.axis);self.assertEqual([len(f[m]) for m in MODES],[2,4,10])
    def test_polarity_gain(self):
        a,_=features(self.z,self.axis);b,_=features(self.z*np.array([-2,3,-4,5,6]),self.axis)
        for m in MODES:np.testing.assert_allclose(a[m],b[m],atol=1e-12)
    def test_no_channel_reanchor(self):
        z=self.z.copy();z[:,1]+=100*np.exp(-.5*((np.arange(300)-25)/4)**2)*1j
        a,p=features(self.z,self.axis);b,q=features(z,self.axis)
        np.testing.assert_array_equal(a['single'],b['single']);self.assertEqual(p,q)
    def test_invalid(self):
        for z in (self.z[:30],self.z[:,:4],self.z*np.nan,np.zeros_like(self.z)):
            with self.assertRaises(ValueError):features(z,self.axis)
    def test_confidence(self):
        model=fit(np.eye(4),LABELS);self.assertEqual(confidence(np.eye(4)[0],model),1.);self.assertEqual(confidence(np.ones(4)/4,model),0.)
    def test_folds(self):
        rows=[(s,d,l,self.z*np.exp(1j*i*.3)) for s in SOILS for d in DEPTHS for i,l in enumerate(LABELS)]
        frozen={'folds':{s:{'axis':self.axis,'operating_points':{'0.02':{'limits':{'projected':0}}}} for s in SOILS}}
        for p,v in evaluate(rows,frozen).items():
            self.assertEqual(len(v['records']),36);self.assertEqual(len({x['index'] for x in v['records']}),36)
            self.assertTrue(all(x['detected'] for x in v['records']))
            for m in MODES:self.assertEqual(np.sum(v['confusion'][m]),36)
    def test_low_confidence_does_not_cancel_detection(self):
        r={'soil':'Coop','depth':'10cm','label':LABELS[0],'detected':True,'predictions':{'single':LABELS[0]},'confidence':{'single':MARGIN/2}}
        m=summarize([r],'single')['all']['all'];self.assertEqual(m['correct'],1);self.assertEqual(m['confident'],0)
if __name__=='__main__':unittest.main()
