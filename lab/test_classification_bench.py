import tempfile
import unittest
from pathlib import Path
from classification_bench import report, exact_p

class TestClassification(unittest.TestCase):
    def run_rows(self, rows):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.csv'; p.write_text('scenario,trial_id,configuration,truth,response\n'+'\n'.join(rows)+'\n')
            return report(p,'A','B')
    def test_signal_vs_correct(self):
        s=self.run_rows(['coin,1,A,nonferrous,ferrous','coin,1,B,nonferrous,nonferrous'])['strata'][0]
        self.assertEqual(s['metrics']['signal']['a']['rate'],1)
        self.assertEqual(s['metrics']['correct']['a']['rate'],0)
        self.assertEqual(s['metrics']['correct']['only_b'],1)
    def test_blank(self):
        s=self.run_rows(['blank,1,A,blank,mixed','blank,1,B,blank,none'])['strata'][0]
        self.assertEqual(s['metrics']['signal']['a']['count'],1)
        self.assertEqual(s['metrics']['correct']['b']['count'],1)
    def test_ferrous(self):
        s=self.run_rows(['iron,1,A,ferrous,nonferrous','iron,1,B,ferrous,ferrous'])['strata'][0]
        self.assertEqual(s['metrics']['nonferrous_call']['a']['count'],1)
    def test_mixed_truth(self):
        with self.assertRaises(ValueError): self.run_rows(['c,1,A,blank,none','c,1,B,ferrous,ferrous'])
    def test_duplicate(self):
        with self.assertRaises(ValueError): self.run_rows(['c,1,A,blank,none']*2)
    def test_unpaired(self):
        with self.assertRaises(ValueError): self.run_rows(['c,1,A,blank,none'])
    def test_invalid_response(self):
        with self.assertRaises(ValueError): self.run_rows(['c,1,A,blank,nope','c,1,B,blank,none'])
    def test_exact(self):
        self.assertEqual(exact_p(0,0),1);self.assertEqual(exact_p(0,6),.03125); self.assertEqual(exact_p(3,3),1)
    def test_stratified(self):
        rows=['c,1,A,blank,none','c,1,B,blank,none','c,2,A,nonferrous,mixed','c,2,B,nonferrous,nonferrous']
        self.assertEqual(len(self.run_rows(rows)['strata']),2)


class TestMatched(unittest.TestCase):
    def run_matched(self, rows, configs=('A','B','C')):
        from classification_bench import report_matched
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.csv'
            p.write_text('scenario,trial_id,configuration,truth,response\n'+'\n'.join(rows)+'\n')
            return report_matched(p, configs)
    def test_three_way(self):
        rows=['coin,1,A,nonferrous,nonferrous','coin,1,B,nonferrous,none','coin,1,C,nonferrous,mixed']
        r=self.run_matched(rows)
        self.assertEqual(r['matched_placements'],1)
        self.assertEqual([x['configurations'] for x in r['comparisons']],[['A','B'],['A','C'],['B','C']])
        self.assertEqual(r['comparisons'][0]['strata'][0]['metrics']['correct']['only_a'],1)
        self.assertEqual(r['comparisons'][2]['strata'][0]['metrics']['signal']['only_b'],1)
    def test_incomplete(self):
        with self.assertRaises(ValueError): self.run_matched(['coin,1,A,nonferrous,none','coin,1,B,nonferrous,none'])
    def test_duplicate(self):
        with self.assertRaises(ValueError): self.run_matched(['coin,1,A,nonferrous,none']*2)
    def test_mismatch(self):
        with self.assertRaises(ValueError): self.run_matched(['coin,1,A,nonferrous,none','coin,1,B,blank,none','coin,1,C,nonferrous,none'])
    def test_unknown(self):
        with self.assertRaises(ValueError): self.run_matched(['coin,1,D,nonferrous,none'])
    def test_duplicate_config(self):
        with self.assertRaises(ValueError): self.run_matched([],('A','A','B'))
    def test_blank_false_alarm(self):
        r=self.run_matched(['blank,1,A,blank,none','blank,1,B,blank,ferrous','blank,1,C,blank,none'])
        self.assertEqual(r['comparisons'][0]['strata'][0]['metrics']['signal']['only_b'],1)


class TestPairedDifferenceInterval(unittest.TestCase):
    def test_no_discordance_not_equivalence(self):
        from classification_bench import paired_difference_ci
        lo, hi = paired_difference_ci(0, 0, 20)
        self.assertAlmostEqual(hi, 1 - .0125 ** (1/20))
        self.assertAlmostEqual(lo, -hi)
        self.assertGreater(hi, .1)

    def test_symmetry_and_bounds(self):
        from classification_bench import paired_difference_ci
        for a, b, n in [(3, 8, 20), (20, 0, 20), (0, 1, 1), (100, 100, 1000)]:
            lo, hi = paired_difference_ci(a, b, n)
            rev_lo, rev_hi = paired_difference_ci(b, a, n)
            self.assertAlmostEqual(lo, -rev_hi)
            self.assertAlmostEqual(hi, -rev_lo)
            self.assertLessEqual(-1, lo)
            self.assertLessEqual(hi, 1)
            self.assertLessEqual(lo, (a-b)/n)
            self.assertGreaterEqual(hi, (a-b)/n)

    def test_invalid_counts(self):
        from classification_bench import paired_difference_ci
        for args in [(0, 0, 0), (-1, 1, 2), (2, 2, 3)]:
            with self.assertRaises(ValueError):
                paired_difference_ci(*args)

    def test_large_sample_precision(self):
        from classification_bench import paired_difference_ci
        self.assertLess(paired_difference_ci(0, 0, 100)[1], .05)

    def test_exact_upper_inversion(self):
        import math
        from classification_bench import _binomial_upper
        for k, n in [(1, 20), (8, 20), (19, 20), (60, 100)]:
            p = _binomial_upper(k, n)
            cdf = sum(math.comb(n, i) * p**i * (1-p)**(n-i) for i in range(k+1))
            self.assertAlmostEqual(cdf, .0125, places=10)

    def test_report_integration(self):
        from classification_bench import paired_difference_ci
        r = TestClassification().run_rows(['c,1,A,nonferrous,none','c,1,B,nonferrous,nonferrous'])
        self.assertEqual(r['strata'][0]['metrics']['correct']['paired_difference_ci_95'], paired_difference_ci(0,1,1))
        r = TestMatched().run_matched(['c,1,A,blank,none','c,1,B,blank,ferrous','c,1,C,blank,none'])
        self.assertEqual(r['comparisons'][0]['strata'][0]['metrics']['signal']['paired_difference_ci_95'], paired_difference_ci(0,1,1))


class TestDigCandidate(unittest.TestCase):
    def test_mixed_iron_is_dig_candidate_not_strict_nonferrous(self):
        s=TestClassification().run_rows(['iron,1,A,ferrous,mixed','iron,1,B,ferrous,ferrous'])['strata'][0]['metrics']
        self.assertEqual(s['nonferrous_call']['a']['count'],0)
        self.assertEqual(s['dig_candidate']['only_a'],1)
        self.assertEqual(s['dig_candidate']['b']['count'],0)
        self.assertEqual(s['correct']['a']['count'],0)

    def test_all_responses(self):
        responses=['none','ferrous','nonferrous','mixed','unclassified']
        rows=[f'coin,{i},{c},nonferrous,{r if c=="A" else "none"}' for i,r in enumerate(responses) for c in ('A','B')]
        s=TestClassification().run_rows(rows)['strata'][0]['metrics']
        self.assertEqual(s['dig_candidate']['a']['count'],2)
        self.assertEqual(s['signal']['a']['count'],4)
        self.assertEqual(s['correct']['a']['count'],1)
        self.assertAlmostEqual(s['dig_candidate']['difference_a_minus_b'],.4)

    def test_matched_mode(self):
        r=TestMatched().run_matched(['iron,1,A,ferrous,mixed','iron,1,B,ferrous,none','iron,1,C,ferrous,nonferrous'])
        self.assertEqual(r['comparisons'][0]['strata'][0]['metrics']['dig_candidate']['only_a'],1)
        self.assertEqual(r['comparisons'][1]['strata'][0]['metrics']['dig_candidate']['difference_a_minus_b'],0)
