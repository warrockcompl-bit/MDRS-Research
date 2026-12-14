#!/usr/bin/env python3
"""Fixed-plan paired validation for physical coin/iron/blank trials (stdlib only)."""
import argparse
import csv
import hashlib
import io
import json
import math
from functools import lru_cache
from pathlib import Path
from classification_bench import RESPONSES, TRUTHS


# These exact published plans were explicitly designated exploratory. Bind the
# classification to bytes, not a mutable filename or a guessed sample-size rule.
HISTORICAL_EXPLORATORY_PLAN_DIGESTS = frozenset({
    'c1bf95041109d095df5483e348fa8332ada03dc100861572b0ccdd341251c260',  # v113 example
    '090dcf89fed64a32dc5d56cc35932c361ac57fc7b51cf2f618b0b418626c63da',  # v120 example/default
    '8e931d46d1b2f0fed43d883ae013325b3d63751d0238910ff46c256473d99966',  # v187 pilot
    '600751ebedc7b5a69cca7de1884b7800f1870a9f0782372d8a5145ae6dc440a6',  # v205 quick pilot
})
EXPLORATORY_PLAN_DIGESTS = HISTORICAL_EXPLORATORY_PLAN_DIGESTS | {
    'dfc5ae21d43e3ac871f9584f5dd943b6509f72f463a945128bae0d13b64f1969',  # v220 range/separation pilot; never a historical inferential export
}


def historical_exploratory_plan(plan_sha):
    return plan_sha.lower() in HISTORICAL_EXPLORATORY_PLAN_DIGESTS


def exploratory_plan(plan_sha):
    return plan_sha.lower() in EXPLORATORY_PLAN_DIGESTS


@lru_cache(maxsize=2048)
def upper(k, n, alpha):
    """Conservative one-sided exact binomial upper confidence bound."""
    if type(k) is not int or type(n) is not int or not 0 <= k <= n or n < 1 or not 0 < alpha < 1:
        raise ValueError('Invalid binomial parameters')
    if k == n:
        return 1.0
    if k == 0:
        return min(1.0, math.nextafter(-math.expm1(math.log(alpha)/n), 1.0))
    coeff = [math.lgamma(n+1)-math.lgamma(j+1)-math.lgamma(n-j+1) for j in range(k+1)]
    lo, hi = 0.0, 1.0
    for _ in range(52):
        p = (lo+hi)/2
        lp, lq = math.log(p), math.log1p(-p)
        cdf = math.fsum(math.exp(c+j*lp+(n-j)*lq) for j,c in enumerate(coeff))
        if cdf > alpha:
            lo = p
        else:
            hi = p
    return hi


def lower(k, n, alpha):
    return max(0.0, 1-upper(n-k,n,alpha))


def gate(lo, hi, limit, direction):
    if direction == 'max':
        return 'PASS' if hi <= limit else 'FAIL' if lo > limit else 'INCONCLUSIVE'
    return 'PASS' if lo >= limit else 'FAIL' if hi < limit else 'INCONCLUSIVE'


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key in plan')
        result[key] = value
    return result


def reject_nonfinite(_):
    raise ValueError('Nonfinite JSON constant in plan')


def validate_plan(plan_bytes, expected_sha256):
    digest = hashlib.sha256(plan_bytes).hexdigest()
    if digest != expected_sha256.lower():
        raise ValueError('Plan digest mismatch; use the digest recorded before collecting data')
    p = json.loads(plan_bytes, object_pairs_hook=unique_object, parse_constant=reject_nonfinite)
    if not isinstance(p, dict) or type(p.get('schema')) is not int or p['schema'] not in (1, 2):
        raise ValueError('Unknown plan schema')
    # Fail closed: a typo or unsupported criterion must not silently vanish.
    if set(p) != {'schema', 'baseline', 'candidate', 'strata'}:
        raise ValueError('Missing or unsupported plan field')
    a,b = p['baseline'],p['candidate']
    if not all(isinstance(x,str) and x.strip() for x in (a,b)) or a == b:
        raise ValueError('Distinct nonempty configurations required')
    strata = p['strata']
    if not isinstance(strata,list) or not strata:
        raise ValueError('No planned strata')
    expected, keys = {}, set()
    improvements = {}
    for s in strata:
        if not isinstance(s, dict):
            raise ValueError('Invalid stratum')
        scenario, truth, ids = s.get('scenario'),s.get('truth'),s.get('trial_ids')
        if not isinstance(scenario,str) or not scenario.strip() or not isinstance(truth,str) or truth not in TRUTHS or (scenario,truth) in keys:
            raise ValueError('Invalid/duplicate stratum')
        required_fields = {'scenario', 'truth', 'trial_ids', 'limit'}
        if truth == 'nonferrous':
            required_fields |= {'min_signal', 'min_dig_candidate'}
        allowed_fields = required_fields | ({'improvement'} if p['schema'] == 2 else set())
        if not required_fields <= set(s) <= allowed_fields:
            raise ValueError('Missing or unsupported stratum field')
        keys.add((scenario,truth))
        if not isinstance(ids,list) or not 1 <= len(ids) <= 10000:
            raise ValueError('Invalid planned trial count')
        limit=s['limit']
        if type(limit) not in (int,float) or not math.isfinite(limit) or not 0 <= limit <= 1:
            raise ValueError('Invalid limit')
        if truth=='nonferrous':
            for floor in ('min_signal','min_dig_candidate'):
                v=s[floor]
                if type(v) not in (int,float) or not math.isfinite(v) or not 0 < v <= 1:
                    raise ValueError('Invalid candidate detection floor')
        if 'improvement' in s:
            if p['schema'] != 2:
                raise ValueError('Improvement endpoints require schema 2')
            imp = s['improvement']
            allowed = {'signal', 'dig_candidate'} if truth == 'nonferrous' else {'signal' if truth == 'blank' else 'dig_candidate'}
            if not isinstance(imp, dict) or not imp or not set(imp) <= allowed:
                raise ValueError('Invalid improvement metrics')
            for metric, delta in imp.items():
                if type(delta) not in (int, float) or not math.isfinite(delta) or not 0 < delta < 1:
                    raise ValueError('Improvement margin must be strictly between 0 and 1')
                improvements[scenario, truth, metric] = delta
        for t in ids:
            if not isinstance(t,str) or not t.strip() or (scenario,t) in expected:
                raise ValueError('Invalid/duplicate planned placement')
            expected[scenario,t]=truth
    if {s['truth'] for s in strata} != TRUTHS:
        raise ValueError('Plan must include blank, ferrous and nonferrous strata')
    if p['schema'] == 2 and not improvements:
        raise ValueError('Schema 2 requires at least one improvement endpoint')
    return p, digest, expected, improvements


def bound_count(strata, improvements):
    return sum(12 if s['truth']=='nonferrous' else 2 for s in strata) + 4*len(improvements)


def assess(plan_bytes, csv_text, expected_sha256, *, expected_observations_sha256=None,
           descriptive=False):
    """Hash and parse the same snapshot; legacy text callers retain text semantics."""
    p, digest, expected, improvements = validate_plan(plan_bytes, expected_sha256)
    a, b, strata = p['baseline'], p['candidate'], p['strata']
    if isinstance(csv_text, bytes):
        raw = csv_text
        basis = 'raw_csv_bytes'
        csv_text = raw.decode('utf-8-sig', errors='strict')
    elif isinstance(csv_text, str):
        raw = csv_text.encode('utf-8', errors='strict')
        basis = 'utf8_encoded_text'
    else:
        raise ValueError('Observations must be bytes or text')
    observation_digest = hashlib.sha256(raw).hexdigest()
    if expected_observations_sha256 is not None and (
        not isinstance(expected_observations_sha256, str)
        or observation_digest != expected_observations_sha256.lower()
    ):
        raise ValueError('Observations digest mismatch')
    reader = csv.DictReader(io.StringIO(csv_text, newline=''), strict=True)
    required={'scenario','trial_id','configuration','truth','response'}
    if not required.issubset(reader.fieldnames or ()) or len(set(reader.fieldnames)) != len(reader.fieldnames):
        raise ValueError('Missing or duplicate CSV columns')
    rows={}
    for r in reader:
        if None in r or any(v is None for v in r.values()) or any(not r.get(k) for k in required):
            raise ValueError('Incomplete or malformed observation')
        k=(r['scenario'],r['trial_id']); c=r['configuration']
        if k not in expected or expected[k]!=r['truth'] or c not in (a,b) or r['response'] not in RESPONSES:
            raise ValueError('Unplanned or invalid observation')
        if (k,c) in rows:
            raise ValueError('Duplicate observation')
        rows[k,c]=r['response']
    missing = 2*len(expected)-len(rows)
    result={'plan_sha256':digest,'observations_sha256':observation_digest,
            'observations_digest_basis':basis,'planned_pairs':len(expected),'observations':len(rows),'missing_observations':missing,
            'status':'INCONCLUSIVE','strata':[], 'limitations':'Requires independent randomized placements, fixed configuration, no selective exclusion. Does not verify physical procedure or independence. Nonferrous signal is not proof of coin localization; dig_candidate is a declared response policy.'}
    if descriptive:
        result['status'] = 'DESCRIPTIVE_COMPLETE' if not missing else 'DESCRIPTIVE_PARTIAL'
        result['claim'] = 'DESCRIPTIVE_ONLY'
    elif missing:
        return result
    # Simultaneous bounds: blank/iron endpoints use 2 one-sided bounds;
    # paired noninferiority uses 4 per metric plus 2 for each absolute floor.
    count=bound_count(strata, improvements)
    alpha=.05/count
    if not descriptive:
        result['one_sided_alpha']=alpha
    if not descriptive and p['schema'] == 2:
        result['claim']='PREDECLARED_IMPROVEMENT_WITH_SAFEGUARDS'
        result['confidence_bound_count']=count
    for s in strata:
        truth=s['truth']; n=len(s['trial_ids']); limit=s['limit']
        pairs = [(rows[(s['scenario'], t), a], rows[(s['scenario'], t), b])
                 for t in s['trial_ids']
                 if ((s['scenario'], t), a) in rows and ((s['scenario'], t), b) in rows]
        predicates={'signal':lambda r:r!='none','dig_candidate':lambda r:r in ('nonferrous','mixed')}
        metrics=['signal','dig_candidate'] if truth=='nonferrous' else ['signal' if truth=='blank' else 'dig_candidate']
        for metric in metrics:
            pred=predicates[metric]; x=[(pred(ra),pred(rb)) for ra,rb in pairs]
            ka=sum(u for u,v in x); kb=sum(v for u,v in x)
            entry={'scenario':s['scenario'],'truth':truth,'metric':metric,'n':len(x),'baseline_count':ka,'candidate_count':kb}
            if descriptive:
                plus = sum(v and not u for u, v in x)
                minus = sum(u and not v for u, v in x)
                entry.update({'planned_pairs': n, 'only_candidate': plus, 'only_baseline': minus,
                              'estimate': (plus - minus) / len(x) if x else None})
                result['strata'].append(entry)
                continue
            if truth=='nonferrous':
                plus=sum(v and not u for u,v in x); minus=sum(u and not v for u,v in x)
                lo=max(-1.0,lower(plus,n,alpha)-upper(minus,n,alpha)); hi=min(1.0,upper(plus,n,alpha)-lower(minus,n,alpha))
                direction='min'; boundary=-limit
                entry.update({'only_candidate':plus,'only_baseline':minus,'estimate':(plus-minus)/n})
            else:
                lo,hi=lower(kb,n,alpha),upper(kb,n,alpha); direction='max'; boundary=limit
                entry['estimate']=kb/n
            entry.update({'interval':[lo,hi],'direction':direction,'boundary':boundary,'status':gate(lo,hi,boundary,direction)})
            result['strata'].append(entry)
            if truth=='nonferrous':
                floor=s['min_'+metric]
                lo,hi=lower(kb,n,alpha),upper(kb,n,alpha)
                result['strata'].append({'scenario':s['scenario'],'truth':truth,'metric':metric+'_absolute','n':n,'baseline_count':ka,'candidate_count':kb,'estimate':kb/n,'interval':[lo,hi],'direction':'min','boundary':floor,'status':gate(lo,hi,floor,'min')})
            margin=improvements.get((s['scenario'],truth,metric))
            if margin is not None:
                # Positive improvement means more hits for a target, fewer calls for a control.
                favorable, unfavorable = (sum(v and not u for u,v in x), sum(u and not v for u,v in x))
                if truth != 'nonferrous':
                    favorable, unfavorable = unfavorable, favorable
                lo=max(-1.0,lower(favorable,n,alpha)-upper(unfavorable,n,alpha))
                hi=min(1.0,upper(favorable,n,alpha)-lower(unfavorable,n,alpha))
                result['strata'].append({'scenario':s['scenario'],'truth':truth,'metric':metric+'_improvement',
                    'n':n,'baseline_count':ka,'candidate_count':kb,'favorable_pairs':favorable,
                    'unfavorable_pairs':unfavorable,'estimate':(favorable-unfavorable)/n,
                    'interval':[lo,hi],'direction':'min','boundary':margin,'status':gate(lo,hi,margin,'min')})
    if descriptive:
        return result
    statuses={x['status'] for x in result['strata']}
    result['status']='FAIL' if 'FAIL' in statuses else 'PASS' if statuses=={'PASS'} else 'INCONCLUSIVE'
    return result


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('plan',type=Path); cli.add_argument('observations',type=Path);cli.add_argument('--sha256',required=True)
    cli.add_argument('--observations-sha256', help='Optional separately recorded SHA-256 of exact CSV bytes')
    cli.add_argument('--descriptive', action='store_true',
                     help='Summarize complete pairs without confidence bounds or a qualification decision; automatic for published exploratory plans')
    cli.add_argument('-o',type=Path)
    args=cli.parse_args()
    try:
        result=assess(args.plan.read_bytes(),args.observations.read_bytes(),args.sha256,
                      expected_observations_sha256=args.observations_sha256,
                      descriptive=args.descriptive or exploratory_plan(args.sha256))
        out=json.dumps(result,indent=2,allow_nan=False)+'\n'
        if args.o:
            with args.o.open('x',encoding='utf-8') as f:f.write(out)
        else:print(out,end='')
    except (ValueError,TypeError,KeyError,OSError,csv.Error) as e:cli.error(str(e))

if __name__=='__main__':main()
