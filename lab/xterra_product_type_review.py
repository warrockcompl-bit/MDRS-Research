#!/usr/bin/env python3
"""Exact-build product type wire layout and passive identity evidence. No USB I/O."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import tempfile
from crypto_trace import disassemble
from updater_pe import PE
from xterra_host_semantics import PIN, require
from xterra_session_review import read_session, correlate

# ProductTypeCommand typed registration -> callback -> parser, then three
# independent big-endian reads. Do not assign undocumented field names.
WINDOWS = (
    (0x1626d70, 0x1626e10, {0x1626e04:'mov DWORD PTR [eax],0x26342cc'}),
    (0x164cf02, 0x164cf23, {0x164cf13:'mov DWORD PTR [edx+0x20],0x1626ee0',
                           0x164cf1a:'mov DWORD PTR [edx+0x1c],0x1626d70'}),
    (0x1626ee0, 0x1626f07, {0x1626efb:'call 0x168c700'}),
    (0x168c700, 0x168c8c0, {
        0x168c759:'mov DWORD PTR [esi+0x1],0x1402',
        0x168c7a9:'cmp BYTE PTR [esp+0x14],0x2',
        0x168c832:'movzx edx,BYTE PTR [eax]',
        0x168c83a:'movzx ebx,BYTE PTR [eax+0x1]',
        0x168c83e:'shl edx,0x8',0x168c841:'or edx,ebx',
        0x168c852:'mov WORD PTR [esi+0xa],dx',
        0x168c863:'movzx edx,BYTE PTR [eax+0x2]',
        0x168c86d:'movzx ebx,BYTE PTR [eax+0x3]',
        0x168c871:'shl edx,0x8',0x168c874:'or edx,ebx',
        0x168c879:'mov WORD PTR [esi+0xc],dx',
        0x168c893:'movzx edx,BYTE PTR [eax+0x4]',
        0x168c89a:'add eax,0x6',0x168c8a2:'movzx ebx,BYTE PTR [eax-0x1]',
        0x168c8a6:'shl edx,0x8',0x168c8af:'or edx,ebx',
        0x168c8b4:'mov WORD PTR [eax+0xe],dx',
    }),
)
RTTI = 'ZN4mlsw6muppet13ControlCentre10setHandlerINS0_7control18ProductTypeCommand'


def verify_host(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != PIN:
        raise ValueError('Different host build')
    pe = PE(data)
    ti = 0x26342cc
    name = pe.string(pe.u32(pe.off(ti-pe.base)+4)-pe.base)
    if not name.startswith(RTTI):
        raise ValueError('Product type RTTI mismatch')
    with tempfile.TemporaryDirectory() as tmp:
        snap = Path(tmp)/'host.exe'
        snap.write_bytes(data)
        checks = []
        for start, end, required in WINDOWS:
            rows = dict(disassemble(snap, start, end))
            checks.extend(require(rows, va, ins) for va, ins in required.items())
    return {'typeinfo_va':hex(ti), 'rtti_prefix':RTTI, 'instructions':checks}


def product_fields(payload):
    if len(payload) != 6:
        raise ValueError('Expected exactly six product type response bytes')
    return list(struct.unpack('>3H', payload))


def summarize_messages(messages):
    pairs, _, unresolved = correlate(messages)
    records = []
    for req, resp in sorted(pairs, key=lambda x:x[0].packet):
        if req.route in ('direct','wrapped') and req.selector == 0x14:
            records.append({'route':req.route, 'request_packet':req.packet,
                            'response_packet':resp.packet,
                            'fields_u16be':product_fields(resp.payload)})
    return {'product_type_responses':records, 'unresolved_frames':len(unresolved),
            'individual_field_meanings':'not established',
            'physical_processor_mapping':'not established'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('exe', type=Path)
    p.add_argument('capture', type=Path)
    a = p.parse_args()
    host = verify_host(a.exe)
    base, messages = read_session(a.capture.read_bytes())
    print(json.dumps({'schema':1, 'host_sha256':PIN, 'host':host,
                      'capture_sha256':base['capture_sha256'],
                      'capture':summarize_messages(messages),
                      'native_io':False, 'raw_payload_exported':False},indent=2))

if __name__ == '__main__':
    main()
