#!/usr/bin/env python3
"""Reproduce exact-build host command identification; offline, no payload export."""
import argparse
import hashlib
import json
import tempfile
from pathlib import Path
from collections import Counter
from updater_pe import PE
from crypto_trace import disassemble
from xterra_session_review import read_session, correlate

PIN = '6b4aa573cf85cd9387e84c8e0a9299c832e22d743a51ebc221fcf4b3b252907d'
# selector, named C++ command, typeinfo, manager entry, registration start,
# mov eax immediate, stack selector argument, request kind, indirect dispatch.
WITNESSES = (
 (0x14,'ProductTypeCommand',0x2633fe4,0x161f720,0x11daa3f,0x11daa8f,0x11daadc,0x11daae4,0x11daaf4),
 (0x6e,'ProductModelCommand',0x2633fec,0x161f880,0x11db921,0x11db94f,0x11db99a,0x11db9a2,0x11db9b2),
 (0x11,'SerialNumberCommand',0x2633ff4,0x161f9e0,0x11dc431,0x11dc45f,0x11dc4aa,0x11dc4b2,0x11dc4c2),
 (0x23,'HardwareVersionCommand',0x2634004,0x161fca0,0x11dde31,0x11dde5f,0x11ddeaa,0x11ddeb2,0x11ddec2),
 (0x03,'SoftwareVersionCommand',0x263400c,0x161fe00,0x11de94f,0x11de99f,0x11de9ec,0x11de9f4,0x11dea04),
 (0x38,'UserVerificationCodeCommand',0x2634014,0x1620100,0x11df831,0x11df85f,0x11df8aa,0x11df8b2,0x11df8c2),
 (0x6f,'UpgradeableComponentValidityCommand',0x2634034,0x1620680,0x11e2fbf,0x11e300f,0x11e305c,0x11e3064,0x11e3074),
)


def require(rows, addr, instruction):
    if rows.get(addr) != instruction:
        raise ValueError(f'Instruction witness mismatch at {addr:#x}')
    return {'va':hex(addr),'instruction':instruction}


def verify_host(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != PIN:
        raise ValueError('Different host build; no semantic mapping established')
    # Analyze a private snapshot so PE and objdump see the same bytes.
    with tempfile.TemporaryDirectory() as tmp:
        snapshot=Path(tmp)/'host.exe'
        snapshot.write_bytes(data)
        return verify_snapshot(snapshot, data)


def verify_snapshot(path, data):
    pe = PE(data)
    results = []
    for selector,name,ti,manager,reg,imm,arg,kind,call in WITNESSES:
        ptr=pe.u32(pe.off(ti-pe.base)+4)
        rtti=pe.string(ptr-pe.base)
        prefix=f'ZN4fwup21MuppetCommandExchangeIN4mlsw6muppet7control{len(name)}{name}EE5start'
        if not rtti.startswith(prefix):
            raise ValueError(f'RTTI mismatch for {name}')
        manager_rows=dict(disassemble(path,manager,manager+0xa0))
        checks=[a for a,s in manager_rows.items() if s==f'mov DWORD PTR [eax],{ti:#x}']
        if len(checks)!=1:
            raise ValueError(f'Manager typeinfo witness missing or ambiguous: {name}')
        rows=dict(disassemble(path,reg,call+2))
        evidence=[require(manager_rows,checks[0],f'mov DWORD PTR [eax],{ti:#x}'),
                  require(rows,reg,f'mov DWORD PTR [ebp-0x17c],{manager:#x}'),
                  require(rows,imm,f'mov eax,{selector:#x}'),
                  require(rows,arg,f'mov DWORD PTR [esp+0x4],{selector:#x}'),
                  require(rows,kind,'mov BYTE PTR [esp],0x2'),
                  require(rows,call,'call eax')]
        results.append({'selector':f'{selector:04X}','command':name,'rtti_prefix':prefix,
                        'typeinfo_va':hex(ti),'instructions':evidence})
    return results


def summarize_capture(raw, host):
    mapping={int(row['selector'],16):row['command'] for row in host}
    base,messages=read_session(raw)
    pairs,events,unresolved=correlate(messages)
    records=[]
    for req,resp in sorted(pairs,key=lambda pair:pair[0].packet):
        name=mapping.get(req.selector) if req.route in ('direct','wrapped') else None
        r={'route':req.route,'selector':f'{req.selector:04X}','command':name,
           'request_packet':req.packet,'response_packet':resp.packet,
           'response_payload_bytes':len(resp.payload)}
        # Explicit non-identifying single-byte fields only, no serial/UVC or masks.
        if name in ('HardwareVersionCommand','ProductModelCommand') and len(resp.payload)==1:
            r['reported_byte']=resp.payload[0]
        records.append(r)
    counts=Counter((e.route,e.selector) for e in events)
    return {'capture_sha256':base['capture_sha256'],'pairs':len(pairs),
            'named_pairs':sum(r['command'] is not None for r in records),
            'unresolved_frames':len(unresolved),'transactions':records,
            'events':[{'route':r,'selector':f'{s:04X}','count':n,
                       'solicited_command_name':mapping.get(s),
                       'event_semantics':'not established'} for (r,s),n in sorted(counts.items())],
            'raw_payload_exported':False,'native_command_io':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('exe',type=Path);p.add_argument('capture',type=Path)
    a=p.parse_args(); host=verify_host(a.exe)
    print(json.dumps({'schema':1,'host_sha256':PIN,'host_witnesses':host,
                      'capture':summarize_capture(a.capture.read_bytes(),host)},indent=2))

if __name__=='__main__':main()
