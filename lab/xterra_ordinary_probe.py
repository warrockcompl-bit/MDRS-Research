#!/usr/bin/env python3
"""Offline analysis of legacy USB probe records; transport observations only."""
import argparse
from collections import Counter
import json
from pathlib import Path
from xterra_capture_inventory import ordinary_capture, Inventory
from xterra_update_capture import records, descriptor_rows, decode_message
from xterra_wire_review import LIMIT


def parse_windows(m):
    if not isinstance(m, dict) or set(m) != {'schema','screen','baseline','stimulus'} or type(m['schema']) is not int or m['schema'] != 1:
        raise ValueError('Invalid marker schema')
    if m['screen'] not in ('detect','pc','other','unknown'):
        raise ValueError('Invalid screen observation')
    out = {}
    for key in ('baseline','stimulus'):
        pair = m[key]
        if not isinstance(pair, list) or len(pair)!=2 or any(type(x) is not int or not 0 < x < 10**14 for x in pair):
            raise ValueError('Expected epoch-millisecond marker pair')
        start, end = pair
        if not 1000 <= end-start <= 120000:
            raise ValueError('Invalid window duration')
        out[key]=(start*1000,end*1000)
    if out['baseline'][1] > out['stimulus'][0]:
        raise ValueError('Overlapping or reversed windows')
    return out


def passive_probe(raw, markers):
    windows=parse_windows(markers)
    # Reuse the exact descriptor-scoped framing/CRC check; fail rather than
    # classify corrupt or incomplete logical data as a silent detector.
    base=ordinary_capture(raw)
    first,key,_,_ = next(row for row in descriptor_rows(records(raw)) if row[2]==0x1C6E)
    times={}
    counts={name:Counter() for name in windows}
    inventories={name:Inventory() for name in windows}
    buffers={1:bytearray(),129:bytearray()}
    starts={}
    previous=None
    cross=reversals=worst_reversal=0
    def phase(t):
        return next((name for name,(a,b) in windows.items() if a<=t<b),None)
    for i,k,ep,transfer,info,status,_,extra,data in records(raw,times):
        t=times[i]
        if previous is not None and t<previous:
            reversals+=1
            worst_reversal=max(worst_reversal,previous-t)
            if phase(previous)!=phase(t) or previous-t>1000:
                raise ValueError('Non-monotonic timestamps; window attribution unsafe')
        previous=t
        if k!=key or i<=first or transfer!=1 or ep not in buffers:
            continue
        active=phase(t)
        if active is not None:
            c=counts[active]
            direction='in' if ep==129 else 'out'
            c[f'{direction}_'+('submissions' if info==0 else 'completions')]+=1
            if status:
                c[f'{direction}_error_packets']+=1
            if ep==129 and info==1 and not status:
                c['in_ok_completions']+=1
                if data:
                    c['in_payload_reports']+=1
                    if not any(data): c['in_zero_only_reports']+=1
        if not data:
            continue
        # All nonempty reports were checked in ordinary_capture above.
        buf=buffers[ep]
        for byte in data:
            if byte:
                if not buf: starts[ep]=active
                buf.append(byte)
            elif buf:
                msg,_=decode_message(bytes(buf));buf.clear()
                start=starts.pop(ep)
                if start==active and active is not None:
                    inventories[active].observe(ep,msg)
                elif start!=active:
                    cross+=1
    if not times:
        raise ValueError('No timestamps')
    coverage={name: times[first]<=a and max(times.values())>=b for name,(a,b) in windows.items()}
    result={}
    keys=('in_submissions','in_completions','in_ok_completions','in_payload_reports','in_zero_only_reports',
          'in_error_packets','out_submissions','out_completions','out_error_packets')
    for name in windows:
        report=inventories[name].report()
        c=counts[name]
        if not coverage[name]: obs='CAPTURE_COVERAGE_NOT_ESTABLISHED'
        elif report['directions']['in']['messages']: obs='INBOUND_LOGICAL_MESSAGES_OBSERVED'
        elif c['in_payload_reports']>c['in_zero_only_reports']: obs='NONZERO_REPORT_WITHOUT_COMPLETE_IN_WINDOW_MESSAGE'
        elif c['in_ok_completions']: obs='READ_COMPLETIONS_WITHOUT_LOGICAL_MESSAGES'
        elif c['in_submissions']: obs='READ_SUBMISSIONS_WITHOUT_OBSERVED_SUCCESS'
        else: obs='NO_OBSERVED_READ_SUBMISSIONS_OR_SUCCESS'
        result[name]={'duration_ms':(windows[name][1]-windows[name][0])//1000,
                      'capture_coverage_established':coverage[name],
                      'transport':{k:c[k] for k in keys},'logical':report,'observation':obs}
    return {'schema':1,'capture_sha256':base['capture_sha256'],'packets':base['packets'],'pid':base['pid'],
            'screen_observation':markers['screen'],'windows':result,'cross_window_messages_excluded':cross,
            'capture_order_reversals':reversals,'max_reversal_us':worst_reversal,
            'whole_capture':base,'detection_telemetry_established':False,'raw_payload_exported':False,
            'detection_comparison_status': {
                'pc': 'NOT_APPLICABLE_PC_MODE',
                'other': 'NOT_APPLICABLE_UNVERIFIED_MODE',
                'unknown': 'NOT_APPLICABLE_UNVERIFIED_MODE',
                'detect': 'UNVERIFIED_DETECTION_WHILE_USB_CONNECTED',
            }[markers['screen']],
            'detection_comparison_eligible':False,
            'interpretation':'Legacy USB transport observations only. Owner reports that PC mode prevents normal detection. No window is eligible for target-response inference without independent evidence of simultaneous detection and USB data communication. A silent capture does not exclude other interfaces.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('capture',type=Path);p.add_argument('markers',type=Path);p.add_argument('-o','--output',required=True,type=Path)
    a=p.parse_args()
    with a.capture.open('rb') as f:raw=f.read(LIMIT+1)
    report=passive_probe(raw,json.loads(a.markers.read_text(encoding='utf-8-sig')))
    a.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return 0

if __name__=='__main__':raise SystemExit(main())
