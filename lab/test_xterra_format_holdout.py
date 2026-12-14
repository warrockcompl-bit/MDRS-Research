import json
from pathlib import Path
import unittest
import xterra_format_holdout as lab

REPORT = Path(__file__).with_name('xterra_format_controls_v197.json')

class FormatHoldout(unittest.TestCase):
    def setUp(self):
        self.report = json.loads(REPORT.read_text())

    def test_grouped_split_and_case_count(self):
        result = lab.run(self.report)
        strict = result['grouped_leave_one_source_out']['0']
        self.assertEqual(strict['total'], 56)
        self.assertEqual(strict['outcomes'], {'abstain_no_candidate':38, 'unique_correct':14, 'unique_wrong':4})
        self.assertEqual(len({(p['source'], p['truth']) for p in strict['cases']}),56)
        self.assertEqual(strict['by_family']['xz']['unique_correct'],1)

    def test_exclusion_at_relaxed_threshold(self):
        result = lab.run(self.report)
        for target in result['target_candidates'].values():
            self.assertEqual(target['0'], ['xz'])
            self.assertEqual(target['1'], ['shake256', 'xz'])
        self.assertTrue(result['target_conclusion'].startswith('ABSTAIN'))

    def test_duplicate_source_rejected(self):
        self.report['control_sources'][1] = self.report['control_sources'][0]
        with self.assertRaises(ValueError): lab.run(self.report)

    def test_missing_family_rejected(self):
        self.report['control_sources'][0]['families'].pop()
        with self.assertRaises(ValueError): lab.run(self.report)

    def test_unbalanced_rows_rejected(self):
        self.report['control_features']['xz'].pop()
        with self.assertRaises(ValueError): lab.run(self.report)

    def test_nonfinite_feature_rejected(self):
        self.report['control_features']['xz'][0]['lag1'] = float('nan')
        with self.assertRaises(ValueError): lab.run(self.report)

    def test_persisted_external_vectors_reproduce(self):
        evidence = json.loads(REPORT.with_name('xterra_format_holdout_v198.json').read_text())
        _, groups = lab.groups_from_report(self.report)
        env = lab.ranges(groups)
        cases = [(s['name'], f, s['features'][f], env) for s in evidence['external_sources'] for f in s['families']]
        actual = lab.evaluate(cases)
        self.assertEqual(actual, evidence['external_host_holdout'])
        self.assertEqual(actual['0']['by_family']['xz'], {'abstain_no_candidate': 4})
        self.assertEqual(actual['0']['by_family']['aes_ctr']['unique_wrong'], 1)

    def test_holdout_rejects_non_elf(self):
        with self.assertRaises(ValueError):
            lab.run(self.report, [REPORT])

    def test_all_outcomes(self):
        self.assertEqual(lab.outcome('xz',[]),'abstain_no_candidate')
        self.assertEqual(lab.outcome('xz',['xz']),'unique_correct')
        self.assertEqual(lab.outcome('xz',['aes_ctr']),'unique_wrong')
        self.assertEqual(lab.outcome('xz',['aes_ctr','xz']),'ambiguous_includes_truth')
        self.assertEqual(lab.outcome('xz',['aes_ctr','shake256']),'ambiguous_excludes_truth')

if __name__ == '__main__': unittest.main()
