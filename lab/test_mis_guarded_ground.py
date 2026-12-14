import unittest
import json
from pathlib import Path
import numpy as np
from mis_guarded_ground import slopes,trace,HISTORY,LAG,MAX_SLOPE
from mis_stream_replay import reference

class TestGuarded(unittest.TestCase):
    def setUp(self):
        self.rng=np.random.default_rng(105)
        self.z=self.rng.normal(size=1000)+1j*self.rng.normal(size=1000)
        self.a=np.array([1.,0.])
    def test_guard(self):
        for w in (49,97,193):
            t=700; changed=self.z.copy(); changed[t-w+1:]+=100+100j
            self.assertEqual(slopes(self.z,self.a,w)[t],slopes(changed,self.a,w)[t])
    def test_prefix(self):
        for x,y in zip(trace(self.z,self.a),trace(self.z[:700],self.a)):
            np.testing.assert_array_equal(x[:700],y)
    def test_warmup(self):
        for w in (49,97,193):
            x=slopes(self.z,self.a,w)
            self.assertTrue(np.all(x[:HISTORY+LAG+w-1]==0))
    def test_known_slope(self):
        s=self.rng.normal(size=1000)
        b=slopes(.07*s+1j*s,self.a,49)
        np.testing.assert_allclose(b[-200:],.07,atol=1e-12)
    def test_clip(self):
        s=self.rng.normal(size=1000)
        self.assertEqual(slopes(2*s+1j*s,self.a,49)[-1],MAX_SLOPE)
    def test_zero_power(self):
        np.testing.assert_array_equal(slopes(self.z.real,self.a,49),0)
    def test_baseline(self):
        np.testing.assert_array_equal(trace(self.z,self.a)[0],reference(self.z,self.a))
    def test_invalid(self):
        with self.assertRaises(ValueError):slopes(self.z,[2,0],49)
        with self.assertRaises(ValueError):slopes(np.array([np.nan]),self.a,49)
    def test_short(self):
        for a in trace(self.z[:10],self.a):np.testing.assert_array_equal(a,0)
    def test_consensus(self):
        a,b=trace(self.z,self.a)
        self.assertTrue(np.all(np.minimum(a,b)<=a))
    def test_report(self):
        r=json.loads(Path(__file__).with_name('mis_guarded_v105.json').read_text())
        for name,ms in r['pooled'].items():
            for g,v in ms['frozen'].items():
                self.assertLessEqual(ms['consensus_frozen_limit'][g][0],v[0])
            for g,v in r['paired_vs_frozen'][name]['consensus_frozen_limit'].items():
                self.assertEqual(v['new'],0)
                self.assertEqual(sum(v.values()),ms['frozen'][g][1])
if __name__=='__main__':unittest.main()
