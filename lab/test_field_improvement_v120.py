"""Predeclared paired improvement tests; synthetic only."""
import hashlib
import json
import unittest
from field_validation import assess
from test_field_validation import fixture


def updated(n=200, truth='blank', metric='signal', margin=.05, baseline=None, candidate=None):
    p, s, _ = fixture(n)
    p = json.loads(p)
    p['schema'] = 2
    stratum = next(x for x in p['strata'] if x['truth'] == truth)
    stratum['improvement'] = {metric: margin}
    default = {'blank':'none','ferrous':'ferrous','nonferrous':'nonferrous'}[truth]
    if baseline is not None:
        s = s.replace(f',A,{truth},{default}', f',A,{truth},{baseline}')
    if candidate is not None:
        s = s.replace(f',B,{truth},{default}', f',B,{truth},{candidate}')
    return encode(p,s)


def encode(p,s):
    b=json.dumps(p).encode()
    return b,s,hashlib.sha256(b).hexdigest()


def improvement(r):
    return next(x for x in r['strata'] if x['metric'].endswith('_improvement'))


class ImprovementTests(unittest.TestCase):
    def test_blank_improvement(self):
        r=assess(*updated(baseline='mixed'))
        self.assertEqual(r['status'],'PASS')
        self.assertEqual(improvement(r)['estimate'],1)
        self.assertEqual(r['confidence_bound_count'],20)
        self.assertAlmostEqual(r['one_sided_alpha'],.05/20)

    def test_iron_improvement(self):
        r=assess(*updated(truth='ferrous',metric='dig_candidate',baseline='mixed'))
        self.assertEqual(r['status'],'PASS')
        self.assertEqual(improvement(r)['favorable_pairs'],200)

    def test_coin_improvement(self):
        r=assess(*updated(truth='nonferrous',baseline='none'))
        self.assertEqual(r['status'],'PASS')
        self.assertEqual(improvement(r)['estimate'],1)

    def test_no_effect_not_pass(self):
        r=assess(*updated(n=500))
        self.assertEqual(r['status'],'FAIL')
        self.assertEqual(improvement(r)['estimate'],0)

    def test_wrong_direction(self):
        r=assess(*updated(candidate='mixed'))
        self.assertEqual(improvement(r)['estimate'],-1)
        self.assertEqual(r['status'],'FAIL')

    def test_safeguard_blocks(self):
        p,s,h=updated(baseline='mixed')
        r=assess(p,s.replace(',B,nonferrous,nonferrous',',B,nonferrous,none'),h)
        self.assertEqual(improvement(r)['status'],'PASS')
        self.assertEqual(r['status'],'FAIL')

    def test_pilot_inconclusive(self):
        self.assertEqual(assess(*updated(n=20,baseline='mixed'))['status'],'INCONCLUSIVE')

    def test_missing(self):
        p,s,h=updated(baseline='mixed')
        r=assess(p,'\n'.join(s.splitlines()[:-1]),h)
        self.assertEqual(r['status'],'INCONCLUSIVE');self.assertEqual(r['strata'],[])

    def test_invalid_margin(self):
        for v in (True,0,-.1,1,'0.05',float('nan')):
            with self.subTest(v=v), self.assertRaises(ValueError): assess(*updated(margin=v))

    def test_invalid_metric(self):
        with self.assertRaises(ValueError): assess(*updated(metric='dig_candidate'))

    def test_schema1_cannot_silently_ignore(self):
        p,s,_=updated();p=json.loads(p);p['schema']=1
        with self.assertRaises(ValueError):assess(*encode(p,s))

    def test_schema2_needs_goal(self):
        p,s,_=fixture();p=json.loads(p);p['schema']=2
        with self.assertRaises(ValueError):assess(*encode(p,s))

    def test_two_goals(self):
        p,s,_=updated(truth='nonferrous',baseline='none');p=json.loads(p)
        p['strata'][2]['improvement']['dig_candidate']=.05
        r=assess(*encode(p,s)); self.assertEqual(r['confidence_bound_count'],24)
        self.assertEqual(r['status'],'PASS')

    def test_malformed_quoted_csv(self):
        import csv
        p,s,h=updated()
        with self.assertRaises(csv.Error): assess(p,s+'"unterminated',h)

    def test_multiple_strata_margin(self):
        p,s,_=updated(baseline='mixed');p=json.loads(p)
        p['strata'][2]['improvement']={'signal':.05}
        r=assess(*encode(p,s));self.assertEqual(r['confidence_bound_count'],24)
        self.assertNotEqual(r['status'],'PASS')
