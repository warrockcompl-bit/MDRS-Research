import unittest
import numpy as np
from mpt_spectral_audit import trace_at, phase_gap, pair_summary, repeat_summary

class MPTTest(unittest.TestCase):
    def setUp(self):
        self.f=np.array([100.,1000.,10000.]); self.e=np.array([[1+1j,2,3],[4,5+2j,6],[7,8,9+3j]])
    def test_exact_grid(self):
        np.testing.assert_allclose(trace_at(self.f,self.e,self.f),self.e.sum(axis=1))
    def test_unordered_eigenvalues(self):
        np.testing.assert_allclose(trace_at(self.f,self.e,self.f),trace_at(self.f,self.e[:,::-1],self.f))
    def test_log_interpolation(self):
        np.testing.assert_allclose(trace_at(self.f,self.e,[np.sqrt(100*1000)]),(self.e[0].sum()+self.e[1].sum())/2)
    def test_linear_interpolation(self):
        np.testing.assert_allclose(trace_at(self.f,self.e,[550],False),(self.e[0].sum()+self.e[1].sum())/2)
    def test_extrapolation_rejected(self):
        with self.assertRaises(ValueError): trace_at(self.f,self.e,[10])
    def test_unsorted_rejected(self):
        with self.assertRaises(ValueError): trace_at(self.f[::-1],self.e,self.f)
    def test_circular_phase(self):
        self.assertAlmostEqual(phase_gap(np.exp(1j*np.deg2rad(179)),np.exp(1j*np.deg2rad(-179))),2.)
    def test_zero_phase_rejected(self):
        with self.assertRaises(ValueError): phase_gap(0,1)
    def test_repeat_dimensions(self):
        e=np.repeat(self.e[:,:,None],10,axis=2); t=trace_at(self.f,e,self.f);self.assertEqual(t.shape,(3,10));np.testing.assert_allclose(repeat_summary(t)['phase_max_abs_dev_deg'],0,atol=1e-12)
    def test_pair_joint(self):
        t=np.exp(1j*np.deg2rad([[0,0,0,0],[1,5,1,3],[1,1,1,1]]));r=pair_summary(['coin','key4','key6'],t);self.assertEqual(r['pair_count'],2);self.assertEqual(r['single']['5000']['pairs_within_2deg'],2);self.assertEqual(r['park_field_joint']['pairs_within_2deg'],1)

if __name__=='__main__': unittest.main()
