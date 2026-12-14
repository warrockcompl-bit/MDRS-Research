import json
import unittest
from pathlib import Path
import numpy as np
from mis_prefix_audit import prefix_kernel, envelope, hit, summarize
from mis_sample_benchmark import KERNELS

class PrefixAuditTests(unittest.TestCase):
    def test_lengths_and_energy(self):
        for fraction,widths in ((.5,[25,49,97]),(.75,[37,73,145])):
            h=[prefix_kernel(k,fraction) for k in KERNELS]
            self.assertEqual([len(k) for k in h],widths)
            for k in h:self.assertAlmostEqual(np.linalg.norm(k),1)
    def test_affine_rejection(self):
        for fraction in (.5,.75):
            for k in KERNELS:
                h=prefix_kernel(k,fraction)
                self.assertAlmostEqual(float(h.sum()),0,places=12)
                self.assertAlmostEqual(float(np.dot(h,np.arange(len(h)))),0,places=10)
    def test_matched_prefix_orientation(self):
        k=KERNELS[-1];h=prefix_kernel(k,.75);x=k[:len(h)]
        self.assertGreater(abs(np.dot(x,h[::-1])),abs(np.dot(x,h)))
    def test_causality(self):
        rng=np.random.default_rng(52); x=rng.normal(size=300);y=x.copy();y[180:]+=100
        bank=[prefix_kernel(k,.75) for k in KERNELS]
        np.testing.assert_array_equal(envelope(x,bank)[:180],envelope(y,bank)[:180])
    def test_startup(self):
        h=prefix_kernel(KERNELS[-1],.75); x=np.arange(100.)
        np.testing.assert_array_equal(envelope(x,[h]),np.zeros(len(x)))
    def test_strict_threshold(self):
        self.assertIsNone(hit(np.array([0.,1.]),1.))
        self.assertEqual(hit(np.array([0.,1.,2.,3.]),1.),2)
    def test_reject_degenerate(self):
        with self.assertRaises(ValueError):prefix_kernel(np.ones(20),.5)
        with self.assertRaises(ValueError):prefix_kernel(KERNELS[0],0)
    def test_summary(self):
        self.assertEqual(summarize([]),{'n':0})
        self.assertEqual(summarize([-2,0,2])['median'],0)
    def test_saved_paired_consistency(self):
        r=json.loads(Path(__file__).with_name('mis_prefix_v111.json').read_text())
        self.assertEqual(r['sweeps'],1089)
        for method,groups in r['paired'].items():
            for group,p in groups.items():
                self.assertEqual(sum(p.values()),r['pooled']['full'][group][1])
                self.assertEqual(p['both']+p['gained'],r['pooled'][method][group][0])
                self.assertEqual(p['both']+p['lost'],r['pooled']['full'][group][0])
        self.assertTrue(r['union_075_posthoc'])
        for n in ('union_0.5','union_0.75'):
            self.assertEqual(r['first_alarm_delta_samples'][n]['coins']['n'],225)

if __name__=='__main__':unittest.main()
