import unittest
from unittest.mock import patch
import numpy as np
from mis_event_audit import events, scores, scaled, padded, separate
from mis_confidence_audit import decide, metrics
from mis_sequential_audit import feature_windows, GAPS
from mis_sample_benchmark import KERNELS

class EventTests(unittest.TestCase):
    def test_gap_boundary(self):
        v=[0,2,0,0,2,0,2,0]
        self.assertEqual(events(v,1,0),[(1,1),(4,4),(6,6)])
        self.assertEqual(events(v,1,1),[(1,1),(4,6)])
        self.assertEqual(events(v,1,2),[(1,6)])
    def test_strict_threshold_empty(self):
        self.assertEqual(events([0,1,1,0],1,0),[])
    def test_no_suppression(self):
        v=[0,2,0,2,0]
        for g in (0,16,48): self.assertEqual(events(v,1,g)[0][0],1)
    def test_prefix(self):
        rng=np.random.default_rng(22);z=rng.normal(size=500)+1j*rng.normal(size=500)
        np.testing.assert_allclose(scores(z,[1,0])[:,:300],scores(z[:300],[1,0]))
    def test_scale_and_shift(self):
        x=np.exp(-.5*((np.arange(385)-192)/25)**2).astype(complex)
        a=scaled(x,[1,0],.01,2)
        va=scores(padded(a),[1,0]).max(axis=0);vb=scores(padded(a,64),[1,0]).max(axis=0)
        self.assertAlmostEqual(va.max(),.02);self.assertAlmostEqual(vb.max(),.02)
        self.assertEqual(int(vb.argmax()-va.argmax()),64)
    def test_distinct_runs(self):
        self.assertTrue(separate([0,2,0,2,0],1,0,1,3))
        self.assertFalse(separate([0,2,0,2,0],1,1,1,3))
        self.assertFalse(separate([0,2,0,2,0],1,0,1,1))
    def test_cancellation(self):
        x=np.exp(-.5*((np.arange(385)-192)/25)**2).astype(complex)
        y=padded(x);self.assertFalse(events(scores(y-y,[1,0]).max(axis=0),.01,0))

class ConfidenceTests(unittest.TestCase):
    def test_abstention(self):
        self.assertIsNone(decide('coin',.9,'other',.9,'agree8_32'))
        self.assertIsNone(decide('coin',.9,'coin',.01,'margin32'))
        self.assertEqual(decide('coin',.1,'coin',.9,'agree8_32_margin'),'coin')
    def test_alarm_independent(self):
        self.assertIsNone(decide(None,None,None,None,'base32'))
        self.assertEqual(decide(None,None,'other',.5,'base32'),'other')
    def test_metrics_denominators(self):
        r=[{'truth':'coin','decisions':{'a':'other'}},{'truth':'other','decisions':{'a':None}},{'truth':'coin','decisions':{'a':'coin'}}]
        self.assertEqual(metrics(r,'a'),dict(n=3,accepted=2,correct=1,wrong=1,abstain=1,coin_called_other=1,other_called_coin=0))

class SequentialTests(unittest.TestCase):
    def test_windows_and_deadlines(self):
        z=np.zeros((400,5),complex);first=60;deadline=92;k=KERNELS[0]
        for g in GAPS:z[deadline+1+g:deadline+1+g+len(k),1]+=k
        a=(np.array([1.,0.,0.,1.]),90,0)
        with patch('mis_sequential_audit.anchors',return_value=(first,{'32':a})):
            _,out,delays=feature_windows(z,[1,0],.1)
            np.testing.assert_equal(out['single'],a[0][:2]);np.testing.assert_equal(out['simultaneous'],a[0])
            for g in GAPS:
                self.assertEqual(delays[f'sequential_{g}'],32+g+len(k))
                np.testing.assert_allclose(out[f'sequential_{g}'][:2],a[0][:2])
            changed=z.copy();changed[deadline+1+len(k):,1]+=100j
            _,out2,_=feature_windows(changed,[1,0],.1)
            np.testing.assert_equal(out['sequential_0'],out2['sequential_0'])
    def test_missing_window(self):
        with patch('mis_sequential_audit.anchors',return_value=(60,{'32':(np.ones(4),90,2)})):
            _,out,_=feature_windows(np.ones((100,5)),[1,0],.1)
            self.assertTrue(all(out[f'sequential_{g}'] is None for g in GAPS))
    def test_no_alarm(self):
        first,out,delay=feature_windows(np.zeros((300,5)),[1,0],1.)
        self.assertIsNone(first);self.assertTrue(all(x is None for x in out.values()));self.assertFalse(delay)

if __name__=='__main__':unittest.main()
