import unittest
import numpy as np
from mis_spatial_audit import responses, first_alarm, path_lengths, center_travel, stats, BANKS

class SpatialAuditTests(unittest.TestCase):
    def test_no_alarm(self):
        self.assertIsNone(first_alarm(np.zeros((3,200)),1,BANKS['full']))
    def test_strict_threshold(self):
        r=np.ones((3,200)); self.assertIsNone(first_alarm(r,1,BANKS['full']))
    def test_first_not_peak(self):
        r=np.zeros((3,300));r[2,193]=2;r[0,210]=8
        self.assertEqual(first_alarm(r,1,BANKS['full']),(193,2))
        self.assertEqual(first_alarm(r,1,BANKS['49+97']),(210,0))
    def test_winner(self):
        r=np.zeros((3,300));r[:,200]=[2,4,3]
        self.assertEqual(first_alarm(r,1,BANKS['full']),(200,1))
    def test_startup(self):
        r=responses(np.ones(200)*1j,[0,1]); self.assertTrue(np.all(r[2,:192]==0))
    def test_causal(self):
        z=np.random.default_rng(22).normal(size=300)+0j
        r=responses(z,[1,0]);z[230:]+=100
        np.testing.assert_array_equal(r[:,:230],responses(z,[1,0])[:,:230])
    def test_path_displacement(self):
        p=np.zeros((49,3));p[:25,0]=np.arange(25);p[25:,0]=np.arange(23,-1,-1)
        a=path_lengths(p);s=center_travel(p,a,48,0)
        self.assertEqual(s,{'path_cm':24.,'displacement_cm':24.,'window_path_cm':48.})
        self.assertEqual(a[-1],48);self.assertEqual(np.linalg.norm(p[-1]-p[0]),0)
    def test_curved_path(self):
        p=np.zeros((97,3));p[49:,0]=np.r_[np.arange(1,25),np.arange(23,-1,-1)]
        s=center_travel(p,path_lengths(p),96,1)
        self.assertEqual(s['path_cm'],48);self.assertEqual(s['displacement_cm'],0)
    def test_reject_incomplete(self):
        p=np.zeros((48,3));self.assertRaises(ValueError,center_travel,p,path_lengths(p),47,0)
    def test_invalid_positions(self):
        self.assertRaises(ValueError,path_lengths,np.zeros((2,2)))
        self.assertRaises(ValueError,path_lengths,np.array([[0,0,np.nan]]))
    def test_statistics(self):
        self.assertEqual(stats([]),{'n':0});self.assertEqual(stats([1,2,3])['median'],2)

if __name__=='__main__':unittest.main()
