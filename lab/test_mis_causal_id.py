import unittest
import numpy as np
from mis_causal_id import anchors, evaluate, DELAYS, MODES
from mis_multifrequency_id import features, LABELS, SOILS
from mis_coin_benchmark import DEPTHS

class CausalIDTest(unittest.TestCase):
    def setUp(self):
        t=np.arange(600)
        self.z=np.exp(-.5*((t-240)/16)**2)[:,None]*np.exp(1j*np.arange(1,6)*.3)[None,:]
        self.axis=[0,1];self.limit=.1
    def test_prefix_invariance(self):
        first,a=anchors(self.z,self.axis,self.limit)
        for d in DELAYS:
            end=first+d+1
            z=self.z.copy();z[end:]*=1000j
            for variant in (z,self.z[:end]):
                f,b=anchors(variant,self.axis,self.limit)
                self.assertEqual(f,first)
                np.testing.assert_allclose(a[str(d)][0],b[str(d)][0],atol=1e-12)
                self.assertEqual(a[str(d)][1:],b[str(d)][1:])
    def test_oracle(self):
        _,a=anchors(self.z,self.axis,self.limit)
        f,p=features(self.z,self.axis)
        np.testing.assert_allclose(a['oracle'][0],f['dual'],atol=1e-12)
        self.assertGreater(p,self.limit)
    def test_missing_deadline(self):
        first,_=anchors(self.z,self.axis,self.limit)
        _,a=anchors(self.z[:first+1],self.axis,self.limit)
        self.assertIsNotNone(a['0']);self.assertIsNone(a['8'])
    def test_no_alarm(self):
        first,a=anchors(np.zeros_like(self.z),self.axis,self.limit)
        self.assertIsNone(first);self.assertTrue(all(v is None for v in a.values()))
    def test_too_short(self):
        first,a=anchors(self.z[:10],self.axis,self.limit)
        self.assertIsNone(first)
    def test_bad_input(self):
        for z,lim in [(self.z[:,0],.1),(self.z*np.nan,.1),(self.z,-1)]:
            with self.assertRaises(ValueError):anchors(z,self.axis,lim)
    def test_anchor_available(self):
        first,a=anchors(self.z,self.axis,self.limit)
        for d in DELAYS:self.assertLessEqual(a[str(d)][1],first+d)
    def test_folds(self):
        rows=[(s,d,l,self.z*np.exp(1j*i*.1)) for s in SOILS for d in DEPTHS for i,l in enumerate(LABELS)]
        frozen={'folds':{s:{'axis':self.axis,'operating_points':{'0.02':{'limits':{'projected':.01}}}} for s in SOILS}}
        out=evaluate(rows,frozen)
        for p in out.values():
            self.assertEqual(len(p['records']),36*len(MODES)*2)
            self.assertEqual(p['summary']['0_1']['all']['available'],36)
if __name__=='__main__':unittest.main()
