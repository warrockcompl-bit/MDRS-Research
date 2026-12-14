#!/usr/bin/env python3
"""Paired, offline evaluation of detection versus usable target classification."""
import argparse
import csv
import json
import math
from fractions import Fraction
from functools import lru_cache
from itertools import combinations
import io
from pathlib import Path
from bench_analysis import wilson

TRUTHS = {'nonferrous', 'ferrous', 'blank'}
RESPONSES = {'none', 'nonferrous', 'ferrous', 'mixed', 'unclassified'}


def exact_p(a, b):
    """Two-sided exact McNemar test, conditional on discordant pairs."""
    n = a + b
    if not n:
        return 1.0
    return float(min(1, Fraction(2 * sum(math.comb(n, i) for i in range(min(a, b)+1)), 2**n)))



@lru_cache(maxsize=256)
def _binomial_upper(k, n):
    """One-sided exact binomial upper bound at tail probability 0.0125."""
    if k == n:
        return 1.0
    if k == 0:
        return -math.expm1(math.log(0.0125) / n)
    # Invert P(X <= k) = 0.0125. Logs avoid underflow of individual
    # binomial coefficients; only an upper bound rounded outward is returned.
    coeffs = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
              for i in range(k + 1)]
    lo, hi = 0.0, 1.0
    for _ in range(52):
        p = (lo + hi) / 2
        lp, lq = math.log(p), math.log1p(-p)
        cdf = math.fsum(math.exp(c + i * lp + (n - i) * lq)
                        for i, c in enumerate(coeffs))
        if cdf > 0.0125:
            lo = p
        else:
            hi = p
    return hi


def paired_difference_ci(only_a, only_b, n):
    """Conservative 95% CI for p(A only) - p(B only).

    Four one-sided exact binomial bounds, each with alpha=0.0125;
    Bonferroni gives >=95% joint coverage without assuming the discordant
    counts are independent. Assumes independent identically distributed pairs.
    """
    if n <= 0 or min(only_a, only_b) < 0 or only_a + only_b > n:
        raise ValueError('Invalid discordant counts')
    ua, ub = _binomial_upper(only_a, n), _binomial_upper(only_b, n)
    la = 0.0 if only_a == 0 else 1 - _binomial_upper(n - only_a, n)
    lb = 0.0 if only_b == 0 else 1 - _binomial_upper(n - only_b, n)
    return [max(-1.0, la - ub), min(1.0, ua - lb)]


def report(path, a, b):
    if not a or not b or a == b:
        raise ValueError('Distinct configuration names required')
    with open(path, newline='', encoding='utf-8-sig') as f:
        return _report_rows(csv.DictReader(f), a, b)


def _report_rows(reader, a, b):
    groups = {}
    required = {'scenario', 'trial_id', 'configuration', 'truth', 'response'}
    if not required.issubset(reader.fieldnames or ()):
        raise ValueError('Missing columns')
    for row in reader:
        if any(not row.get(k) for k in required) or None in row:
            raise ValueError('Incomplete or malformed row')
        if row['truth'] not in TRUTHS or row['response'] not in RESPONSES or row['configuration'] not in (a,b):
            raise ValueError('Unknown truth, response or configuration')
        key = (row['scenario'], row['trial_id'])
        entry = groups.setdefault(key, {'truth': row['truth'], 'responses': {}})
        if entry['truth'] != row['truth'] or row['configuration'] in entry['responses']:
            raise ValueError('Mismatched truth or duplicate configuration')
        entry['responses'][row['configuration']] = row['response']
    if not groups or any(set(x['responses']) != {a,b} for x in groups.values()):
        raise ValueError('Missing paired observations')
    result=[]
    for scenario, truth in sorted({(key[0], entry['truth']) for key, entry in groups.items()}):
        pairs=[x['responses'] for key,x in groups.items() if key[0] == scenario and x['truth'] == truth]
        n=len(pairs)
        metrics={'signal':lambda r: r!='none', 'nonferrous_call':lambda r:r=='nonferrous', 'dig_candidate':lambda r:r in ('nonferrous', 'mixed'), 'correct':lambda r:r==('none' if truth=='blank' else truth)}
        stats={}
        for name, predicate in metrics.items():
            x=[(predicate(p[a]),predicate(p[b])) for p in pairs]
            oa=sum(u and not v for u,v in x); ob=sum(v and not u for u,v in x)
            ka=sum(u for u,v in x); kb=sum(v for u,v in x)
            stats[name]={'a':{'count':ka,'rate':ka/n,'wilson_95':wilson(ka,n)},'b':{'count':kb,'rate':kb/n,'wilson_95':wilson(kb,n)},'only_a':oa,'only_b':ob,'difference_a_minus_b':(oa-ob)/n,'mcnemar_exact_p':exact_p(oa,ob),'paired_difference_ci_95':paired_difference_ci(oa,ob,n)}
        result.append({'scenario':scenario,'truth':truth,'pairs':n,'responses':{c:{r:sum(p[c]==r for p in pairs) for r in sorted(RESPONSES)} for c in (a,b)},'metrics':stats})
    return {'configurations':[a,b],'strata':result,'limitations':'Independent randomized paired placements required. Mixed and unclassified are signals but not strict correct classifications. For blank, signal measures false alarms; for ferrous, nonferrous_call measures strict false nonferrous calls and dig_candidate counts nonferrous or mixed responses under a predeclared dig-both policy. On nonferrous targets dig_candidate is a permissive opportunity metric, not proof of correct classification. Paired difference intervals use conservative exact binomial Bonferroni bounds for each metric/stratum, not joint coverage across metrics or comparisons. Exact p values are exploratory, not corrected for multiple comparisons. No physical measurements supplied.'}

def report_matched(path, configurations):
    """All pairwise comparisons on the same complete randomized placements."""
    configurations = list(configurations)
    if len(configurations) < 3 or len(set(configurations)) != len(configurations) or not all(configurations):
        raise ValueError('At least three distinct configuration names required')
    required = ('scenario', 'trial_id', 'configuration', 'truth', 'response')
    groups = {}
    with open(path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        if not set(required).issubset(reader.fieldnames or ()):
            raise ValueError('Missing columns')
        rows = list(reader)
    for row in rows:
        if None in row or any(not row.get(k) for k in required):
            raise ValueError('Incomplete or malformed row')
        c = row['configuration']
        if c not in configurations or row['truth'] not in TRUTHS or row['response'] not in RESPONSES:
            raise ValueError('Unknown truth, response or configuration')
        key = (row['scenario'], row['trial_id'])
        g = groups.setdefault(key, (row['truth'], set()))
        if g[0] != row['truth'] or c in g[1]:
            raise ValueError('Mismatched truth or duplicate configuration')
        g[1].add(c)
    if not groups or any(g[1] != set(configurations) for g in groups.values()):
        raise ValueError('Incomplete matched placement')
    comparisons = []
    for a, b in combinations(configurations, 2):
        stream = io.StringIO()
        writer = csv.DictWriter(stream, fieldnames=required, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(row for row in rows if row['configuration'] in (a,b))
        stream.seek(0)
        comparisons.append(_report_rows(csv.DictReader(stream), a, b))
    return {'configurations': configurations, 'matched_placements': len(groups),
            'comparisons': comparisons, 'limitations': 'All comparisons use complete matched placements. Pairwise intervals and p values are not adjusted across comparisons; no aggregate ranking. No physical measurements implied.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('csv',type=Path);p.add_argument('a');p.add_argument('b');p.add_argument('additional', nargs='*');p.add_argument('-o',type=Path); args=p.parse_args()
    try: s=json.dumps(report_matched(args.csv,[args.a,args.b,*args.additional]) if args.additional else report(args.csv,args.a,args.b),indent=2,allow_nan=False)+'\n'
    except (ValueError,OSError) as e: p.error(str(e))
    if args.o: args.o.write_text(s,encoding='utf-8')
    else: print(s,end='')
