#!/usr/bin/env python3
"""Describe observed timing and payload equality, not guessed device semantics."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median
from xterra_session_review import read_session, correlate
from xterra_wire_review import LIMIT


def summarize(raw):
    timing = []
    base, messages = read_session(raw, timing_sink=lambda units, ticks: timing.append((units, ticks)))
    units, ticks = timing[0]
    pairs, events, unresolved = correlate(messages)
    def ms(delta):
        return round(delta / units * 1000, 9)
    def time(msg):
        return ticks[msg.packet - 1]
    def stats(ds):
        if not ds:
            return None
        return {'min_ms': ms(min(ds)), 'median_ms': ms(median(ds)), 'max_ms': ms(max(ds))}
    requests = [m for m in messages if m.kind == 'request']
    first_req = min((m.packet for m in requests), default=None)
    last_resp = max((b.packet for a,b in pairs), default=None)
    grouped = []
    for key in sorted({m.key for m in events}):
        group = [m for m in events if m.key == key]
        payloads = {m.payload for m in group}
        grouped.append({'route': key[0], 'selector': f'{key[1]:04X}', 'count': len(group),
                        'distinct_payloads': len(payloads),
                        'payload_lengths': sorted({len(p) for p in payloads}),
                        'same_route_response_matches': sum(any(m.payload == b.payload for a,b in pairs if a.key == key) for m in group),
                        'interarrival': stats([time(b)-time(a) for a,b in zip(group,group[1:])])})
    durations = [time(b)-time(a) for a,b in pairs]
    return {'schema':1,'capture_sha256':base['capture_sha256'],
            'timestamp_ticks_per_second':units,'capture_duration_ms':ms(ticks[-1]),
            'timing_basis':'host capture timestamp of packet completing logical frame',
            'matched_pairs':len(pairs),'unresolved_frames':len(unresolved),
            'response_latency':stats(durations),
            'route_latency':[{'route':r,**stats([time(b)-time(a) for a,b in pairs if a.route==r])} for r in sorted({a.route for a,b in pairs})],
            'event_count':len(events),'event_groups':grouped,
            'events_before_first_observed_request':sum(m.packet<first_req for m in events) if first_req is not None else None,
            'events_after_last_matched_response':sum(m.packet>last_resp for m in events) if last_resp is not None else None,
            'event_transitions':[{'from':f'{a[1]:04X}','from_route':a[0],'to':f'{b[1]:04X}','to_route':b[0],'count':n} for (a,b),n in sorted(Counter((a.key,b.key) for a,b in zip(events,events[1:])).items())],
            'raw_payload_exported':False,'native_command_io':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('capture',type=Path)
    args=p.parse_args()
    with args.capture.open('rb') as f:
        print(json.dumps(summarize(f.read(LIMIT+1)),indent=2))

if __name__=='__main__':main()
