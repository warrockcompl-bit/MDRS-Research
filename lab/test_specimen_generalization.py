import unittest
import numpy as np
from specimen_generalization import fit_available,predict_available,evaluate_mis,evaluate_mpt,circular_delta,LABELS,SOILS,MODES
from mis_coin_benchmark import DEPTHS

class TestSpecimen(unittest.TestCase):
    def test_available(self):
        m=fit_available(np.eye(3),LABELS[1:]); self.assertEqual(m[0],LABELS[1:]); self.assertEqual(predict_available(np.eye(3)[0],m),(LABELS[1],1.))
    def test_missing_category(self):
        with self.assertRaises(ValueError):fit_available(np.eye(2),LABELS[:2])
    def test_phase_wrap(self):
        np.testing.assert_allclose(circular_delta([179,-179,0],[-179,179,180]),[2,2,180])
    def test_overlap(self):
        src={'objects':['coinA','coinB','keyA'],'trace_phase_deg':{'coinA':[0,0,0,0],'coinB':[2,2,8,8],'keyA':[100,100,100,100]}}
        m=evaluate_mpt(src)['modes']; self.assertEqual(m['5k']['possible_overlap_pairs']['1.0'],1); self.assertEqual(m['park_field']['possible_overlap_pairs']['1.0'],0)
    def test_no_self_neighbor(self):
        src={'objects':['coinA','coinB','keyA'],'trace_phase_deg':{'coinA':[0]*4,'coinB':[2]*4,'keyA':[100]*4}}
        m=evaluate_mpt(src)['modes']['5k']; self.assertTrue(all(n!=p for n,p in m['nearest'].items()));self.assertEqual(m['coin_correct'],2);self.assertEqual(m['key_correct'],0)
    def test_folds(self):
        t=np.arange(300); z=np.exp(-.5*((t-150)/16)**2)[:,None]*np.exp(1j*np.arange(1,6)*.2)[None,:]
        rows=[(s,d,l,z*np.exp(1j*i*.3)) for s in SOILS for d in DEPTHS for i,l in enumerate(LABELS)]
        frozen={'folds':{s:{'axis':[0,1],'operating_points':{'0.02':{'limits':{'projected':0}}}} for s in SOILS}}
        x=evaluate_mis(rows,frozen)
        self.assertEqual(len(x['held_soil_and_specimen']['folds']),12)
        for f in x['held_soil_and_specimen']['folds']:self.assertEqual((f['train'],f['test']),(18,3))
        for r in x['held_soil_and_specimen']['records']:
            self.assertTrue(r['detected']);self.assertTrue(all(r['predictions'][m]!=r['label'] for m in MODES))
        self.assertEqual(len(x['held_soil_and_specimen']['records']),36)
if __name__=='__main__':unittest.main()
