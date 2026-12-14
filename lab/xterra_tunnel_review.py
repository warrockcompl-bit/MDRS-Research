#!/usr/bin/env python3
"""Exact-build tunnel construction evidence and passive session chronology."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from crypto_trace import disassemble
from updater_pe import PE
from xterra_host_semantics import PIN, require
from xterra_status_review import verify as verify_status, summarize as summarize_status
from xterra_session_review import read_session, correlate

# These are build-specific static witnesses, not a command generator.
WINDOWS = (
    (0x11ce3e0, 0x11ce5e4, {
        0x11ce43b:'call 0x12084f0',
        0x11ce4b8:'mov DWORD PTR [edi+0xc],0x265ab1c',
        0x11ce4bf:'mov DWORD PTR [edi+0x14],0x265ab4c',
        0x11ce4c6:'mov DWORD PTR [edi+0x18],0x265ab60',
        0x11ce505:'mov BYTE PTR [ebx+0x1e],dl',
        0x11ce508:'mov BYTE PTR [ebx+0x1d],al',
        0x11ce50b:'mov DWORD PTR [esp],0x42',
        0x11ce51c:'call 0xd06d50',
        0x11ce52e:'call 0xd06d50',
        0x11ce540:'call 0xd06d50',
        0x11ce557:'mov DWORD PTR [esp],0xf5',
        0x11ce55e:'call DWORD PTR [eax+0x10]',
        0x11ce570:'mov DWORD PTR [esp],0x44',
        0x11ce59f:'call 0xd06d50',
        0x11ce5b1:'call 0xd06d50',
        0x11ce5c3:'call 0xd06d50',
        0x11ce5da:'mov DWORD PTR [esp],0xf5',
        0x11ce5e1:'call DWORD PTR [eax+0x10]',
    }),
    (0x115f030, 0x115f0e2, {
        0x115f076:'and eax,0xf',
        0x115f07f:'or eax,0x10',
        0x115f08b:'or eax,0x20',
        0x115f09e:'call 0xd06d50',
        0x115f0b0:'call 0xd06d50',
        0x115f0c1:'call 0xd06c40',
        0x115f0d8:'mov DWORD PTR [esp],0xf4',
        0x115f0df:'call DWORD PTR [eax+0x10]',
    }),
    (0x115f160, 0x115f27c, {
        0x115f1a8:'cmp BYTE PTR [ebp-0x50],0xf4',
        0x115f1c4:'test cl,0x10',
        0x115f230:'mov ebx,DWORD PTR [ebp-0x54]',
        0x115f233:'and ecx,0xf',
        0x115f236:'cmp cl,BYTE PTR [ebx+0x12]',
        0x115f239:'jne 0x115f1d0',
        0x115f265:'call 0xd077d0',
        0x115f275:'cmp BYTE PTR [eax+edx*1+0x1],0xff',
    }),
    (0x1673050, 0x1673058, {0x1673050:'sub ecx,0x8',0x1673053:'jmp 0x115f160'}),
)


def verify_tunnel(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != PIN:
        raise ValueError('Different host build')
    pe = PE(data)
    def u32(va):
        return pe.u32(pe.off(va-pe.base))
    ti = 0x2631dd8
    if pe.string(u32(ti+4)-pe.base) != '28TunnelDeviceMuppetConnection':
        raise ValueError('Tunnel RTTI mismatch')
    checks = {0x265ab18:ti, 0x265ab2c:0x115f030,
              0x265ab38:0x115f160, 0x265ab48:ti, 0x265ab54:0x1673050}
    for va, expected in checks.items():
        if u32(va) != expected:
            raise ValueError(f'Tunnel vtable witness mismatch at {va:#x}')
    with tempfile.TemporaryDirectory() as tmp:
        snap = Path(tmp)/'host.exe'
        snap.write_bytes(data)
        evidence = []
        for start,end,required in WINDOWS:
            rows = dict(disassemble(snap,start,end))
            evidence.extend(require(rows,va,ins) for va,ins in required.items())
    return {'type':'TunnelDeviceMuppetConnection','vtable_witnesses':{hex(k):hex(v) for k,v in checks.items()},
            'instructions':evidence}


def chronology(messages):
    pairs, events, unresolved = correlate(messages)
    setup = sorted([(q,r) for q,r in pairs if q.route=='control_f5'],key=lambda x:x[0].packet)
    wrapped = sorted(m.packet for m in messages if m.route=='wrapped' and m.kind=='request')
    setup_requests = sorted((m for m in messages if m.route=='control_f5' and m.kind=='request'),
                            key=lambda m:m.packet)
    earlier_events = [e for e in events if e.route=='wrapped']
    # Scope the conclusion to the observed two setup requests and their ordering.
    expected = [0x42,0x44]
    match = [q.selector for q in setup_requests] == expected and [q.selector for q,r in setup] == expected
    ordered = bool(match and wrapped and setup[0][0].packet < setup[1][0].packet
                   and max(r.packet for q,r in setup) < min(wrapped))
    # The first wrapped request may overlap the second setup response, so record
    # both the request chronology and response chronology independently.
    request_order = bool(match and wrapped and max(q.packet for q,r in setup)<min(wrapped))
    first_setup = setup_requests[0].packet if setup_requests else None
    return {'setup_pairs':[{'selector':f'{q.selector:02X}', 'request_packet':q.packet,
                            'response_packet':r.packet, 'request_payload_bytes':len(q.payload),
                            'response_payload_bytes':len(r.payload)} for q,r in setup],
            'setup_sequence_matches_host':match,'wrapped_request_count':len(wrapped),
            'first_wrapped_request_packet':min(wrapped) if wrapped else None,
            'setup_requests_before_first_wrapped_request':request_order,
            'setup_responses_before_first_wrapped_request':ordered,
            'wrapped_events_before_first_setup':sum(e.packet<first_setup for e in earlier_events) if first_setup is not None else None,
            'unresolved_frames':len(unresolved)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('capture',type=Path)
    a=parser.parse_args()
    # Snapshot both host inspections so the previous names and new witnesses
    # refer to the same bytes. Capture is also read once.
    with tempfile.TemporaryDirectory() as tmp:
        snap=Path(tmp)/'host.exe';snap.write_bytes(a.exe.read_bytes())
        host=verify_tunnel(snap);old,_=verify_status(snap)
    raw=a.capture.read_bytes()
    status=summarize_status(raw,old);base,messages=read_session(raw)
    timing=chronology(messages)
    print(json.dumps({'schema':1,'host_sha256':PIN,'host':host,
                      'capture_sha256':base['capture_sha256'],
                      'named_control_pairs':status['named_pairs'],
                      'total_pairs':status['pairs'],'tunnel':timing,
                      'setup_field_semantics':'not fully established',
                      'native_command_io':False,'raw_payload_exported':False},indent=2))

if __name__=='__main__':main()
