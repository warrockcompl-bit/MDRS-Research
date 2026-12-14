import json
import unittest
from pathlib import Path
import numpy as np
from mis_id_drift_audit import disturb, classify, metrics, evaluate, SCENARIOS
from mis_causal_id import anchors, evaluate as reference_evaluate
from mis_multifrequency_id import LABELS, SOILS
from mis_coin_benchmark import DEPTHS

class DriftTests(unittest.TestCase):
    def setUp(self):
        t=np.arange(600)
        self.z=np.exp(-.5*((t-240)/16)**2)[:,None]*np.exp(1j*np.arange(1,6)*.3)[None,:]
    def test_nominal(self):
        np.testing.assert_array_equal(disturb(self.z,SCENARIOS['nominal']),self.z)
    def test_phase(self):
        q=disturb(self.z,(5,5,1,0,0));np.testing.assert_allclose(q,self.z*np.exp(1j*np.deg2rad(5)))
    def test_drift_endpoints(self):
        z=np.ones((11,5),complex);q=disturb(z,(0,-5,1,0,0))
        np.testing.assert_allclose(np.angle(q[:,0],deg=True),np.linspace(0,-5,11),atol=1e-12)
    def test_iq_gain(self):
        z=np.full((8,5),1+2j);np.testing.assert_allclose(disturb(z,(0,0,2,.05,0)),2.1+3.8j)
    def test_second_channel_only(self):
        q=disturb(self.z,(0,0,1,0,5));np.testing.assert_array_equal(q[:,[0,2,3,4]],self.z[:,[0,2,3,4]])
        np.testing.assert_allclose(q[:,1],self.z[:,1]*np.exp(1j*np.deg2rad(5)))
        a,b=anchors(self.z,[0,1],.1),anchors(q,[0,1],.1)
        self.assertEqual(a[0],b[0]);self.assertEqual(a[1]['32'][1:],b[1]['32'][1:]);np.testing.assert_array_equal(a[1]['32'][0][:2],b[1]['32'][0][:2])
    def test_bad_data(self):
        for z,spec in [(self.z[:,0],SCENARIOS['nominal']),(self.z*np.nan,SCENARIOS['nominal']),(self.z,(0,0,0,0,0)),(self.z,(0,0,1,1,0)),(self.z,(0,np.inf,1,0,0))]:
            with self.assertRaises(ValueError):disturb(z,spec)
    def test_missing_classification(self):
        self.assertEqual(classify((None,{'32':None}),1,None),(None,None,None,None))
    def test_metrics(self):
        a=(12,18,'coin',.5);b=(15,20,'other',.5);c=(None,None,None,None)
        r=metrics([('coin',a,b),('coin',a,c),('other',b,b)])
        self.assertEqual((r['n'],r['alarms'],r['available'],r['correct'],r['wrong'],r['confident_wrong'],r['newly_wrong'],r['changed_prediction']),(3,2,2,1,1,1,1,2))
        self.assertEqual(r['abs_first_shift_max_samples'],3)
    def test_nominal_folds_and_second_channel_control(self):
        rows=[(s,d,l,self.z*np.exp(1j*i*.1)) for s in SOILS for d in DEPTHS for i,l in enumerate(LABELS)]
        f={'folds':{s:{'axis':[0,1],'operating_points':{'0.02':{'limits':{'projected':.01}}}} for s in SOILS}}
        ref={'protocols':reference_evaluate(rows,f)}
        out=evaluate(rows,f,ref,{k:SCENARIOS[k] for k in ('nominal','second_channel_5deg','phase_+5')})
        for p in out.values():
            a=p['1']['nominal']['all'];b=p['1']['second_channel_5deg']['all']
            self.assertEqual(a['n'],36);self.assertEqual(a,b);self.assertEqual(a['changed_prediction'],0)
    def test_measured_report_invariants(self):
        r=json.loads(Path(__file__).with_name('mis_id_drift_v125.json').read_text())
        self.assertEqual(r['decisions'],443*16*4)
        for p in r['protocols'].values():
            self.assertEqual(p['1']['nominal'],p['1']['second_channel_5deg'])
            for c in p.values():
                for s in c.values():
                    for a in s.values():
                        self.assertEqual(a['correct']+a['wrong'],a['available']);self.assertLessEqual(a['available'],a['alarms']);self.assertLessEqual(a['alarms'],a['n']);self.assertLessEqual(a['confident_wrong'],a['wrong'])
if __name__=='__main__':unittest.main()
