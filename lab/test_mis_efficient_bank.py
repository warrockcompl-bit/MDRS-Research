import unittest
import numpy as np
from mis_efficient_bank import (fir_bank,schedule,box_kernel,box_response,box_bank,SCHEDULES)
from mis_sample_benchmark import KERNELS
from mis_stream_replay import reference

class EfficientBank(unittest.TestCase):
    def setUp(self):self.x=np.random.default_rng(106).normal(size=1500)
    def test_full_reference(self):
        np.testing.assert_allclose(schedule(fir_bank(self.x),len(self.x),(1,1,1)),reference(self.x.astype(complex),[1,0]))
    def test_box_direct(self):
        for k in KERNELS:
            w,m,a,b=box_kernel(len(k));c=np.r_[np.full(w,b),np.full(m,a),np.full(w,b)]
            np.testing.assert_allclose(box_response(self.x,len(k)),abs(np.convolve(self.x,c,'valid')),atol=1e-12)
    def test_box_zero_dc_unit_norm(self):
        for k in KERNELS:
            w,m,a,b=box_kernel(len(k));self.assertAlmostEqual(m*a+2*w*b,0);self.assertAlmostEqual(m*a*a+2*w*b*b,1)
    def test_box_dc_shift(self):
        np.testing.assert_allclose(box_bank(self.x+1000),box_bank(self.x),atol=1e-10)
    def test_box_prefix(self):
        np.testing.assert_array_equal(box_bank(self.x[:487]),box_bank(self.x)[:487])
    def test_schedule_prefix(self):
        for steps in SCHEDULES.values():
            for phase in range(max(steps)):
                np.testing.assert_array_equal(schedule(fir_bank(self.x[:487]),487,steps,phase),schedule(fir_bank(self.x),len(self.x),steps,phase)[:487])
    def test_schedule_subset(self):
        full=schedule(fir_bank(self.x),len(self.x),(1,1,1))
        for steps in SCHEDULES.values():
            for phase in range(max(steps)):
                self.assertTrue(np.all(schedule(fir_bank(self.x),len(self.x),steps,phase)<=full))
    def test_short(self):
        for n in (0,1,48,49,96,97,192,193):
            x=self.x[:n];self.assertEqual(len(box_bank(x)),n)
            for steps in SCHEDULES.values():self.assertEqual(len(schedule(fir_bank(x),n,steps)),n)
    def test_schedule_instants(self):
        b=fir_bank(self.x);n=len(self.x)
        for steps in SCHEDULES.values():
            for phase in range(max(steps)):
                expected=np.zeros(n)
                for k,r,s in zip(KERNELS,b,steps):
                    for j,v in enumerate(r,len(k)-1):
                        if j%s==phase%s:expected[j]=max(expected[j],v)
                np.testing.assert_array_equal(schedule(b,n,steps,phase),expected)
    def test_cost(self):
        self.assertEqual(sum((len(k)+1)/2 for k in KERNELS),171)
        self.assertEqual(sum((len(k)+1)/2/s for k,s in zip(KERNELS,SCHEDULES['medium'])),73.75)

if __name__=='__main__':unittest.main()
