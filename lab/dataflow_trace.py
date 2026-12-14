#!/usr/bin/env python3
"""Bounded static verification of observed firmware-source construction paths."""
import argparse
import json
import re
import struct
from pathlib import Path
from analyze import sha
from updater_pe import PE
from integrity_audit import section
from crypto_trace import disassemble

# Address maps are specific to the two input SHA-256 digests in prior reports.
MAP = {
 'TormentorFirmwareImageExtractor': {
    'constructors': (0x121e0a0,0x121e840,0x121efd0),
    'callers': ((0x1210140,0x1210591,0),(0x1211370,0x1212011,1),
                (0x1218150,0x12185f0,1),(0x12135d0,0x1214271,2),
                (0x1219360,0x12197f6,2),(0x16799b0,0x1679a29,0)),
    'wrapper': 0x1206060,'extractor_call':0x12061a0},
 'Platypus2FirmwareImageExtractor': {
    'constructors': (0x121dbe0,0x121e380,0x121eb10),
    'callers': ((0x120fc10,0x1210061,0),(0x1210e40,0x1211ae1,1),
                (0x1217c90,0x1218130,1),(0x12130a0,0x1213d41,2),
                (0x1218ea0,0x1219336,2),(0x1679420,0x1679499,0)),
    'wrapper':0x1205b80,'extractor_call':0x1205cc0}}

def rtti_name(pe, va):
    """Resolve observed GCC-style vtable -> typeinfo -> name."""
    ti=pe.u32(pe.off(va-pe.base)-4)
    name=pe.u32(pe.off(ti-pe.base)+4)
    return pe.string(name-pe.base)

def direct_call(rows, at, target):
    return any(a==at and s==f'call 0x{target:x}' for a,s in rows)

def messages(rows, raw, base):
    out=[]
    for va,s in rows:
        m=re.search(r',0x([0-9a-f]+)$',s)
        if not m: continue
        p=int(m[1],16)-base
        if 0<=p<len(raw):
            b=raw[p:p+200].split(b'\0',1)[0]
            if len(b)>8 and all(32<=v<127 for v in b):
                out.append({'va':hex(va),'message':b.decode('ascii')})
    return out

def inspect(path, deep, prior):
    d=path.read_bytes(); digest=sha(d)
    if digest!=deep['sha256'] or digest!=prior['sha256']:
        raise ValueError('input changed since earlier audits')
    ext=deep['extractors'][0]; layout=MAP[ext['class']]
    method=int(ext['candidates'][0]['method_vas'][2],16)
    decrypt=prior['crypto_evidence']['decrypt_rtti_candidates'][0]['vtable_address_point']
    pe=PE(d); raw,base=section(pe,'.rdata')
    constructors=[]
    for start in layout['constructors']:
        rows=disassemble(path,start,start+0x1b0)
        hits=[]
        for a,s in rows:
            m=re.fullmatch(r'mov DWORD PTR \[e(?:ax|dx)\+0xc\],0x([0-9a-f]+)',s)
            if m:
                val=int(m[1],16)
                if not base<=val<base+len(raw):continue
                try: name=rtti_name(pe,val)
                except (ValueError,UnicodeError,struct.error):continue
                if name in ('N4mlsw5mlbv318RawBlockDataSourceE','N4mlsw5mlbv317DecryptDataSourceE'):
                    hits.append({'va':hex(a),'vtable':hex(val),'rtti':name})
        ok=any(h['rtti'].endswith('RawBlockDataSourceE') for h in hits) and any(int(h['vtable'],16)==decrypt for h in hits)
        constructors.append({'start':hex(start),'vtable_assignments':hits,'pass':ok})
    callers=[]
    for start,at,i in layout['callers']:
        rows=disassemble(path,start,at+200)
        callers.append({'start':hex(start),'call_va':hex(at),'target':hex(layout['constructors'][i]),
                        'messages':messages(rows,raw,base),'pass':direct_call(rows,at,layout['constructors'][i])})
    wrap=layout['wrapper']; at=layout['extractor_call']
    rows=disassemble(path,method,wrap)
    a=any(s==f'call 0x{wrap:x}' for _,s in rows)
    b=direct_call(disassemble(path,wrap,at+5),at,layout['callers'][0][0])
    return {'file':path.name,'sha256':digest,'extractor':ext['class'], 'constructors':constructors,'callers':callers,
            'extractor_chain':{'method':hex(method),'wrapper':hex(wrap),'wrapper_call_pass':a,'next_call_va':hex(at),'next_call_pass':b,'target':hex(layout['callers'][0][0])},
            'pass':a and b and all(x['pass'] for x in constructors+callers),
            'limitations':'Static call and RTTI evidence on exact versions only. No runtime execution, resource-to-constructor argument provenance, plaintext recovery, or device compatibility established.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('files',nargs='+',type=Path);p.add_argument('-o',type=Path);a=p.parse_args()
    deep={r['file']:r for r in json.loads(Path('deep_pe.json').read_text())};prior={r['file']:r for r in json.loads(Path('integrity_audit.json').read_text())}
    reports=[inspect(f,deep[f.name],prior[f.name]) for f in a.files]
    out=json.dumps(reports,indent=2)+'\n'
    if a.o:a.o.write_text(out)
    else:print(out,end='')
    return int(not all(r['pass'] for r in reports))
if __name__=='__main__':raise SystemExit(main())
