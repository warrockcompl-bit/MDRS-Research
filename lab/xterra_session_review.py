#!/usr/bin/env python3
"""Offline structural transaction analysis of the v161 dedicated capture.
No device access. Raw message bytes remain in memory, never in the JSON report.
"""
import argparse
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
from xterra_wire_review import review, LIMIT

@dataclass(frozen=True)
class Message:
    packet: int
    endpoint: int
    raw: bytes
    route: str
    kind: str
    selector: int
    payload: bytes

    @property
    def key(self):
        return self.route, self.selector


def classify(packet, endpoint, data):
    """Classify observed shapes, not command semantics or arbitrary new frames."""
    body = data[2:-2]
    route = 'unknown'
    kind = 'unknown'
    selector = -1
    payload = b''
    if data[1] == 0xff:
        route = 'direct'
    elif data[1] == 0xf4 and body[:2] in (b'\x11\xff', b'\x21\xff'):
        if (endpoint, body[0]) in ((1, 0x11), (129, 0x21)):
            route = 'wrapped'
            body = body[2:]
    if route in ('direct', 'wrapped') and len(body) >= 3:
        selector = int.from_bytes(body[1:3], 'big')
        payload = body[3:]
        if endpoint == 1 and body[0] == 2 and not payload:
            kind = 'request'
        elif endpoint == 129 and body[0] == 0x82:
            kind = 'response'
        elif endpoint == 129 and body[0] == 0x83:
            kind = 'event'
    elif data[1] == 0xf5 and len(body) == 3 and body[1] == 1:
        route = 'control_f5'
        if endpoint == 1 and body[0] in (0x42, 0x44):
            kind = 'request'
            selector = body[0]
        elif endpoint == 129 and body[0] in (0x82, 0x84):
            kind = 'response'
            selector = body[0] - 0x40
        payload = body[2:]
    return Message(packet, endpoint, data, route, kind, selector, payload)


def correlate(messages):
    """Only unambiguous in-flight request/response associations; no FIFO guesses."""
    pending = {}
    ambiguous = set()
    pairs, events, unresolved = [], [], []
    for msg in messages:
        key = msg.key
        if msg.kind == 'event':
            events.append(msg)
        elif msg.kind == 'request':
            if key in ambiguous:
                unresolved.append(msg)
            elif key in pending:
                ambiguous.add(key)
                unresolved.extend((pending.pop(key), msg))
            else:
                pending[key] = msg
        elif msg.kind == 'response' and key in pending and key not in ambiguous:
            pairs.append((pending.pop(key), msg))
        else:
            unresolved.append(msg)
    unresolved.extend(pending.values())
    return pairs, events, unresolved


def read_session(raw, *, timing_sink=None):
    messages = []
    base = review(raw, frame_sink=lambda *args: messages.append(classify(*args)), timing_sink=timing_sink)
    return base, messages


class OfflineTranscript:
    """Strict finite transcript, not a simulator of unknown device behavior.
    Caller supplies the next exact recorded outbound frame. Only recorded inbound
    frames are returned, in chronological order, until the next outbound frame.
    No USB API, no implicit retries, no fabricated response to unknown requests.
    """
    def __init__(self, messages):
        self._messages = tuple(messages)
        self._pos = 0

    def drain(self):
        result = []
        while self._pos < len(self._messages) and self._messages[self._pos].endpoint == 129:
            result.append(self._messages[self._pos].raw)
            self._pos += 1
        return tuple(result)

    def exchange(self, outbound):
        if self._pos >= len(self._messages):
            raise ValueError('Transcript exhausted')
        msg = self._messages[self._pos]
        if msg.endpoint != 1 or msg.raw != outbound:
            raise ValueError('Not the next recorded request')
        self._pos += 1
        return self.drain()

    @property
    def complete(self):
        return self._pos == len(self._messages)


def summarize(raw):
    base, messages = read_session(raw)
    pairs, events, unresolved = correlate(messages)
    counts = Counter((e.route, e.selector) for e in events)
    versions = {}
    records = []
    for req, resp in sorted(pairs, key=lambda p:p[0].packet):
        records.append({'route':req.route, 'selector':f'{req.selector:04X}',
                        'request_packet':req.packet,'response_packet':resp.packet,
                        'request_payload_bytes':len(req.payload),
                        'response_payload_bytes':len(resp.payload)})
        # Hypothesis from prior host-side three-byte version formatter and
        # exact agreement with independently published combined version.
        if req.selector == 3 and req.route in ('direct','wrapped') and len(resp.payload) == 5:
            versions.setdefault(req.route, []).append('.'.join(map(str, resp.payload[:3])))
    # Only export a candidate if one response per route; never label a chip.
    version_candidate = None
    if set(versions) == {'direct','wrapped'} and all(len(v)==1 for v in versions.values()):
        version_candidate = '-'.join(versions[k][0] for k in ('direct','wrapped'))
    replay = OfflineTranscript(messages)
    inbound = list(replay.drain())
    for msg in messages:
        if msg.endpoint == 1:
            inbound.extend(replay.exchange(msg.raw))
    expected = [m.raw for m in messages if m.endpoint == 129]
    return {'schema':1,'capture_sha256':base['capture_sha256'],
            'frames':len(messages),'matched_pairs':len(pairs),
            'unresolved_frames':len(unresolved),'events':len(events),
            'event_counts':[{'route':r,'selector':f'{s:04X}','count':n} for (r,s),n in sorted(counts.items())],
            'transactions':records,'version_candidate':version_candidate,
            'version_semantics':'corroborated hypothesis, not verified firmware identity',
            'offline_replay_exact':replay.complete and inbound==expected,
            'raw_payload_exported':False,'native_command_io':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture',type=Path)
    args=parser.parse_args()
    with args.capture.open('rb') as f:
        print(json.dumps(summarize(f.read(LIMIT+1)),indent=2))

if __name__=='__main__':
    main()
