#!/usr/bin/env python3
"""Exact-build static status evidence and passive capture review. No USB I/O."""
import argparse
import hashlib
import json
import tempfile
from pathlib import Path
from xterra_host_semantics import PIN, verify_snapshot, require
from updater_pe import PE
from crypto_trace import disassemble
from xterra_session_review import read_session, correlate

# Manager RTTI -> registered callback -> typed parser -> selector/field reads.
TYPES = {
    0x26342fc: 'ZN4mlsw6muppet13ControlCentre10setHandlerINS0_7control22UserLoginStatusCommand',
    0x263432c: 'ZN4mlsw6muppet13ControlCentre10setHandlerINS0_7control35UpgradeableComponentValidityCommand',
    0x263420c: 'ZN4fwup34UpgradeableComponentValidityGetter5startERKSt8functionIFvbjjE',
}
WINDOWS = (
    (0x1628050,0x162805a,{0x1628054:'mov DWORD PTR [eax],0x26342fc'}),
    (0x164e173,0x164e181,{0x164e173:'mov DWORD PTR [edx+0x20],0x1628130',0x164e17a:'mov DWORD PTR [edx+0x1c],0x1627fa0'}),
    (0x1628130,0x1628150,{0x162814b:'call 0x168cdf0'}),
    (0x168ce51,0x168ce58,{0x168ce51:'mov DWORD PTR [esi+0x1],0x5202'}),
    (0x168cf08,0x168cf8d,{0x168cf44:'mov BYTE PTR [edi+0xa],bl',0x168cf5d:'mov BYTE PTR [edi+0xb],cl',0x168cf8a:'mov BYTE PTR [eax+0xc],cl'}),
    (0x16298a0,0x16298aa,{0x16298a4:'mov DWORD PTR [eax],0x263432c'}),
    (0x164f413,0x164f421,{0x164f413:'mov DWORD PTR [edx+0x20],0x1629980',0x164f41a:'mov DWORD PTR [edx+0x1c],0x1629810'}),
    (0x1629980,0x16299a0,{0x162999b:'call 0x168d210'}),
    (0x168d26d,0x168d274,{0x168d26d:'mov DWORD PTR [edi+0x1],0x6f02'}),
    (0x168d330,0x168d3ec,{0x168d36e:'setne BYTE PTR [esi+0xa]',0x168d391:'shl ecx,0x8',0x168d399:'or ecx,ebp',0x168d3aa:'mov DWORD PTR [edx+0xc],ecx',0x168d3d4:'shl ecx,0x8',0x168d3dc:'or ecx,esi',0x168d3e9:'mov DWORD PTR [eax+0x10],ecx'}),
    (0x1625ca0,0x1625ca9,{0x1625ca3:'mov DWORD PTR [eax],0x263420c'}),
    (0x168a6d4,0x168a6e8,{0x168a6d4:'mov DWORD PTR [ebp-0x1c],0x1625da0',0x168a6e1:'mov DWORD PTR [ebp-0x20],0x1625c10'}),
    (0x1625da0,0x1625db5,{0x1625db0:'call 0x168a030'}),
    (0x168a362,0x168a409,{0x168a36a:'mov DWORD PTR [esp],0x1790d40',0x168a399:'mov ecx,DWORD PTR [ecx+0xc]',0x168a3ea:'mov eax,DWORD PTR [eax+0x10]'}),
)


def verify(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != PIN:
        raise ValueError('Different host build')
    pe = PE(data)
    for addr, prefix in TYPES.items():
        ptr = pe.u32(pe.off(addr-pe.base)+4)
        if not pe.string(ptr-pe.base).startswith(prefix):
            raise ValueError('RTTI witness mismatch')
    if pe.string(0x1790d40-pe.base) != 'Received valid flags 0b%1 (valid mask: 0b%2)':
        raise ValueError('Log label witness mismatch')
    with tempfile.TemporaryDirectory() as tmp:
        snap = Path(tmp)/'host.exe'
        snap.write_bytes(data)
        old = verify_snapshot(snap, data)
        evidence = []
        for start,end,checks in WINDOWS:
            rows = dict(disassemble(snap,start,end))
            evidence.extend(require(rows,addr,ins) for addr,ins in checks.items())
    return old, evidence


def component_status(payload):
    """Only solicited 006F payload schema; not event or image authorization."""
    if len(payload) != 9:
        raise ValueError('Expected exactly nine response bytes')
    flags = int.from_bytes(payload[1:5],'big')
    mask = int.from_bytes(payload[5:9],'big')
    return {'status':bool(payload[0]), 'valid_flags':flags, 'valid_mask':mask,
            'flags_equal_mask':flags == mask, 'missing_mask_bits':mask & ~flags}


def summarize(raw, old):
    base, messages = read_session(raw)
    pairs, events, unresolved = correlate(messages)
    mapping = {int(r['selector'],16):r['command'] for r in old}
    mapping[0x52] = 'UserLoginStatusCommand'
    rows = []
    for req, resp in sorted(pairs,key=lambda p:p[0].packet):
        command = mapping.get(req.selector) if req.route in ('direct','wrapped') else None
        row = {'route':req.route,'selector':f'{req.selector:04X}','command':command,'response_bytes':len(resp.payload)}
        if command == 'UserLoginStatusCommand':
            row['three_byte_layout_matches'] = len(resp.payload) == 3
        elif command == 'UpgradeableComponentValidityCommand':
            row['component_status'] = component_status(resp.payload)
        rows.append(row)
    validity_events = [e for e in events if e.selector == 0x6f]
    return {'capture_sha256':base['capture_sha256'],'pairs':len(rows),'named_pairs':sum(r['command'] is not None for r in rows),
            'unresolved_frames':len(unresolved),'transactions':rows,
            'validity_event_count':len(validity_events),'validity_event_payload_sizes':sorted({len(e.payload) for e in validity_events}),
            'event_semantics':'not established','native_command_io':False,'raw_payload_exported':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('exe',type=Path); p.add_argument('capture',type=Path)
    a=p.parse_args(); old,evidence=verify(a.exe)
    print(json.dumps({'schema':1,'host_sha256':PIN,'rtti_prefixes':{hex(k):v for k,v in TYPES.items()},
                      'additional_instruction_witnesses':evidence,'capture':summarize(a.capture.read_bytes(),old)},indent=2))

if __name__=='__main__':main()
