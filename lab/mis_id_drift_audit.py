"""Frozen causal ID stress: test-only phase/gain/IQ errors, no tuning or device I/O."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from mis_multifrequency_id import load, binary, LABELS, SOILS, MARGIN
from mis_causal_id import anchors
from specimen_generalization import fit_available, predict_available

ROOT = Path(__file__).resolve().parent
# phase at start/end (degrees), common gain, differential I/Q gain,
# additional phase on second channel (degrees). All are hypothetical.
SCENARIOS = {
    'nominal': (0, 0, 1, 0, 0),
    **{f'phase_{d:+g}': (d, d, 1, 0, 0) for d in (-5,-2,-1,-.5,.5,1,2,5)},
    'drift_0_to_5': (0,5,1,0,0), 'drift_0_to_minus5': (0,-5,1,0,0),
    'gain_0.8': (0,0,.8,0,0), 'gain_1.2': (0,0,1.2,0,0),
    'iq_imbalance_5pct': (0,0,1,.05,0),
    'joint': (1,1,1.1,.05,0), 'second_channel_5deg': (0,0,1,0,5),
}
DEADLINE = '32'
PROTOCOLS = ('held_soil','held_soil_and_specimen')

def disturb(z, spec):
    z = np.asarray(z)
    start,end,gain,imbalance,second = spec
    if z.ndim != 2 or z.shape[1] != 5 or not len(z) or not np.isfinite(z).all():
        raise ValueError('invalid input')
    if not np.isfinite(spec).all() or gain <= 0 or abs(imbalance) >= 1:
        raise ValueError('invalid disturbance')
    # Drift slope is constant within a recorded sweep; its duration is a
    # scenario definition, not a runtime estimate or classifier input.
    angle = np.linspace(start,end,len(z))[:,None] + np.array([0,second,0,0,0])[None,:]
    q = z*np.exp(1j*np.deg2rad(angle))*gain
    return q.real*(1+imbalance) + 1j*q.imag*(1-imbalance)

def classify(a, channels, model):
    first, aa = a
    x = aa[DEADLINE]
    if x is None:
        return first,None,None,None
    label, margin = predict_available(x[0][:2*channels],model)
    return first,x[1],binary(label),margin

def metrics(records):
    out = dict(n=len(records), alarms=0, available=0, correct=0, wrong=0,
               confident=0, confident_wrong=0, coin_called_other=0,
               changed_prediction=0, changed_first_alarm=0, changed_anchor=0,
               newly_wrong=0, wrong_to_correct=0)
    shifts=[]
    for truth,base,cur in records:
        first,anchor,p,m = cur
        out['alarms'] += first is not None
        out['available'] += p is not None
        out['correct'] += p == truth
        out['wrong'] += p is not None and p != truth
        out['confident'] += m is not None and m >= MARGIN
        out['confident_wrong'] += m is not None and m >= MARGIN and p != truth
        out['coin_called_other'] += truth == 'coin' and p == 'other'
        out['changed_prediction'] += base[2] != p
        out['changed_first_alarm'] += base[0] != first
        out['changed_anchor'] += base[1] != anchor
        out['newly_wrong'] += base[2] == truth and p is not None and p != truth
        out['wrong_to_correct'] += base[2] is not None and base[2] != truth and p == truth
        if first is not None and base[0] is not None:
            shifts.append(abs(first-base[0]))
    out['abs_first_shift_p95_samples'] = float(np.percentile(shifts,95)) if shifts else None
    out['abs_first_shift_max_samples'] = max(shifts,default=None)
    return out

def evaluate(rows, frozen, reference, scenarios=SCENARIOS):
    if 'nominal' not in scenarios or scenarios['nominal'] != SCENARIOS['nominal']:
        raise ValueError('nominal control required')
    out = {p:{str(c):{s:[] for s in scenarios} for c in (1,2)} for p in PROTOCOLS}
    refmaps={p:{(r['index'],r['channels']):r for r in reference['protocols'][p]['records'] if r['mode']==DEADLINE} for p in PROTOCOLS}
    for soil in SOILS:
        f=frozen['folds'][soil]; axis=f['axis']; limit=f['operating_points']['0.02']['limits']['projected']
        nominal_by_channel={c:[anchors(r[3],axis,limit,c) for r in rows] for c in (1,2)}
        test_soil=[i for i,r in enumerate(rows) if r[0]==soil]
        data_by_channel={c:{s:{i:nominal_by_channel[c][i] if s=='nominal' else anchors(disturb(rows[i][3],spec),axis,limit,c) for i in test_soil} for s,spec in scenarios.items()} for c in (1,2)}
        for protocol in PROTOCOLS:
            for held in LABELS if protocol.endswith('specimen') else (None,):
                test=[i for i in test_soil if held is None or rows[i][2]==held]
                for c in (1,2):
                    nominal=nominal_by_channel[c]; data=data_by_channel[c]
                    train=[i for i,r in enumerate(rows) if r[0]!=soil and r[2]!=held and nominal[i][1][DEADLINE] is not None]
                    assert not set(train)&set(test)
                    model=fit_available([nominal[i][1][DEADLINE][0][:2*c] for i in train],[rows[i][2] for i in train])
                    for i in test:
                        base=classify(nominal[i],c,model); ref=refmaps[protocol][i,c]
                        if (base[0],base[1],base[2]) != (ref['first_alarm'],ref['anchor'],ref['prediction']):
                            raise ValueError('v101 reference mismatch')
                        for s in scenarios:
                            cur=classify(data[s][i],c,model)
                            out[protocol][str(c)][s].append((i,binary(rows[i][2]),rows[i][1],base,cur))
    for p in out.values():
        for c in p.values():
            for s, rr in c.items():
                if sorted(r[0] for r in rr)!=list(range(len(rows))):
                    raise AssertionError('coverage mismatch')
                c[s]={g:metrics([(r[1],r[3],r[4]) for r in rr if select(r)]) for g,select in (
                    ('all',lambda r:True),('coins',lambda r:r[1]=='coin'),
                    ('other',lambda r:r[1]=='other'),('deep_coins',lambda r:r[1]=='coin' and r[2]=='10cm'))}
    return out

def run(archive):
    with archive.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    frozen=json.loads((ROOT/'mis_sample_v092.json').read_text())
    reference=json.loads((ROOT/'mis_causal_id_v101.json').read_text())
    if sha!=frozen['archive_sha256'] or sha!=reference['archive_sha256']:
        raise ValueError('archive mismatch')
    rows=load(archive)
    return dict(archive_sha256=sha, sweeps=len(rows), deadline_samples=int(DEADLINE),
                margin=MARGIN, scenarios=SCENARIOS, decisions=len(rows)*len(SCENARIOS)*2*len(PROTOCOLS),
                scope='Synthetic test-only calibration disturbances on reused MIS2019; training and thresholds nominal; no native Target ID or localization.',
                protocols=evaluate(rows,frozen,reference))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('archive',type=Path); p.add_argument('--output',type=Path,required=True); a=p.parse_args()
    result=run(a.archive)
    with a.output.open('x') as f: json.dump(result,f,indent=2,allow_nan=False); f.write('\n')
