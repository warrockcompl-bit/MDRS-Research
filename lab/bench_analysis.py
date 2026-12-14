#!/usr/bin/env python3
"""Read-only analysis of repeated passive TX captures and paired detection tests."""
import argparse
import csv
import json
import math
import statistics
import wave
from pathlib import Path
from tx_spectrum import analyze_wav


def spectrum_series(path, n=8192, windows=8, channel=0, low=1000, high=50000, floor_db=-35):
    if n < 16 or n > 65536 or n & (n-1):
        raise ValueError('Invalid FFT length')
    if not 0 < low < high or not all(math.isfinite(x) for x in (low,high,floor_db)):
        raise ValueError('Invalid analysis band')
    if not 1 <= windows <= 64 or not -120 <= floor_db <= 0:
        raise ValueError('Invalid window count or relative threshold')
    with wave.open(str(path), 'rb') as f:
        rate, frames = f.getframerate(), f.getnframes()
    if frames < n or high >= rate / 2:
        raise ValueError('Insufficient capture or requested band exceeds Nyquist')
    starts = sorted({round(i * (frames-n) / max(1, windows-1)) for i in range(windows)})
    clusters = []
    clipped = 0
    tolerance = 2 * rate / n
    for index, start in enumerate(starts):
        r = analyze_wav(path, n, start, channel, low, high, 32)
        clipped += int(r['clipping_suspected'])
        for p in r['peaks']:
            if p['relative_db'] < floor_db:
                continue
            freq = p['frequency_hz']
            choices = [(abs(freq-statistics.median(c['freq'])), c) for c in clusters if index not in c['windows']]
            choices = [x for x in choices if x[0] <= tolerance]
            if choices:
                c = min(choices, key=lambda x:x[0])[1]
            else:
                c = {'freq':[], 'db':[], 'windows':set()}; clusters.append(c)
            c['freq'].append(freq); c['db'].append(p['relative_db']); c['windows'].add(index)
    peaks = [{'frequency_hz':statistics.median(c['freq']), 'presence_fraction':len(c['windows'])/len(starts), 'relative_db_median':statistics.median(c['db']), 'frequency_span_hz':max(c['freq'])-min(c['freq'])} for c in clusters]
    peaks.sort(key=lambda p:p['frequency_hz'])
    for i,p in enumerate(peaks):
        p['possible_harmonics_of_hz'] = []
        for q in peaks[:i]:
            if q['presence_fraction'] < .5: continue
            k = round(p['frequency_hz']/q['frequency_hz'])
            if 2 <= k <= 20 and abs(p['frequency_hz']-k*q['frequency_hz']) <= tolerance:
                p['possible_harmonics_of_hz'].append(q['frequency_hz'])
    return {'sample_rate_hz':rate, 'fft_samples':n, 'window_starts':starts, 'clipped_windows':clipped, 'band_hz':[low,high], 'floor_relative_db':floor_db, 'peaks':peaks, 'limitations':'Overlapping windows are not independent observations. Harmonic flags are hypotheses, not proof of origin. Passive TX capture cannot establish RX or Multi-IQ processing. Relative amplitudes are not calibrated coil voltages.'}


def wilson(k,n):
    if n == 0: return None
    z=1.959963984540054; p=k/n; den=1+z*z/n
    mid=(p+z*z/(2*n))/den
    radius=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [max(0,mid-radius),min(1,mid+radius)]


def paired_report(path, a, b):
    if not a or not b or a==b: raise ValueError('Two distinct model/profile labels required')
    required={'trial_id','scenario','configuration','hit','target_id'}
    groups={}
    with open(path, newline='', encoding='utf-8-sig') as f:
        reader=csv.DictReader(f)
        if not required.issubset(reader.fieldnames or []): raise ValueError('Missing required columns')
        for row in reader:
            if any(row.get(k) is None for k in required): raise ValueError('Incomplete CSV row')
            if row['configuration'] not in (a,b): raise ValueError('Unexpected configuration')
            key=(row['scenario'],row['trial_id'])
            if not all(key) or row['hit'] not in ('0','1'): raise ValueError('Invalid trial')
            group=groups.setdefault(key,{})
            if row['configuration'] in group: raise ValueError('Duplicate configuration within trial')
            target=row['target_id'].strip()
            if target and (not target.lstrip('-').isdigit() or row['hit']=='0'): raise ValueError('Invalid target ID')
            group[row['configuration']]=(int(row['hit']),int(target) if target else None)
    if not groups or any(set(g)!={a,b} for g in groups.values()): raise ValueError('Missing paired observations')
    out={}
    for scenario in sorted({k[0] for k in groups}):
        pairs=[g for k,g in groups.items() if k[0]==scenario]; n=len(pairs)
        results={}
        for c in (a,b):
            hits=sum(g[c][0] for g in pairs); ids=[g[c][1] for g in pairs if g[c][1] is not None]
            results[c]={'hits':hits,'trials':n,'hit_rate':hits/n,'wilson_95':wilson(hits,n),'id_median':statistics.median(ids) if ids else None,'id_mad':statistics.median(abs(x-statistics.median(ids)) for x in ids) if ids else None,'id_count':len(ids)}
        only_a=sum(g[a][0] and not g[b][0] for g in pairs); only_b=sum(g[b][0] and not g[a][0] for g in pairs)
        out[scenario]={'configurations':results,'only_a':only_a,'only_b':only_b,'hit_rate_difference_a_minus_b':(only_a-only_b)/n}
    return {'configurations':[a,b],'scenarios':out,'limitations':'Wilson intervals assume independent trials; repeated sweeps of one target can violate this. Use randomized independent placements for inference. Blank scenarios measure false alarms, not sensitivity. Target ID scales differ across models; compare stability within each configuration, not raw ID values.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    s=sub.add_parser('spectrum'); s.add_argument('wav'); s.add_argument('--n',type=int,default=8192); s.add_argument('--windows',type=int,default=8); s.add_argument('--channel',type=int,default=0); s.add_argument('--low',type=float,default=1000); s.add_argument('--high',type=float,default=50000); s.add_argument('--floor-db',type=float,default=-35)
    b=sub.add_parser('paired'); b.add_argument('csv'); b.add_argument('a'); b.add_argument('b')
    args=p.parse_args()
    try:
        result=spectrum_series(args.wav,args.n,args.windows,args.channel,args.low,args.high,args.floor_db) if args.cmd=='spectrum' else paired_report(args.csv,args.a,args.b)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (ValueError,OSError,wave.Error) as e: p.error(str(e))
