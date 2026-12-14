#!/usr/bin/env python3
"""Read-only, version-specific static audit of inner metadata readers."""
import argparse, json, re, struct
from pathlib import Path
from analyze import sha, minelab
from crypto_trace import disassemble
from dataflow_trace import MAP
from updater_pe import PE

LAYOUT = {
    'TormentorFirmwareImageExtractor': (0x121cc70, 0x121c3f0, 0x1221ba0, (0x121dcc0,0x121e360,0x121ec10)),
    'Platypus2FirmwareImageExtractor': (0x121c7b0, 0x121bf30, 0x12216e0, (0x121d800,0x121dea0,0x121e750)),
}
LENGTHS = (21,53,40)

def callsites(rows,target):
    return [hex(a) for a,s in rows if s==f'call 0x{target:x}']

def match(rows,pattern):
    return [{'va':hex(a),'instruction':s} for a,s in rows if re.fullmatch(pattern,s)]

def copy_words(rows):
    """Verify eight consecutive loads and stores in the observed 32-byte setter."""
    seq=[s for _,s in rows]
    expected=['mov eax,DWORD PTR [esp+0x4]']
    for i in range(8):
        src='[eax]' if i==0 else f'[eax+0x{i*4:x}]'
        reg='eax' if i==7 else 'edx'
        expected.extend((f'mov {reg},DWORD PTR {src}',f'mov DWORD PTR [ecx+0x{12+i*4:x}],{reg}'))
    expected.append('ret 0x4')
    return seq[:len(expected)]==expected

def metadata_prefix(data):
    return len(data)>=21 and struct.unpack_from('>I',data)[0]==2 and struct.unpack_from('>I',data,11)[0]==1

def inspect(path, prior, integrity):
    data=path.read_bytes(); digest=sha(data)
    if digest!=prior['sha256'] or digest!=integrity['sha256']: raise ValueError('input changed')
    name=prior['extractor']; setter,refsetter,reader,parsers=LAYOUT[name]
    setter_code=disassemble(path,setter,setter+54)
    copied=copy_words(setter_code)
    reads=disassemble(path,reader,reader+0x65)
    virtual=match(reads,r'call DWORD PTR \[eax\+0x10\]')
    pe=PE(data); vt=integrity['crypto_evidence']['decrypt_rtti_candidates'][0]
    target=pe.u32(pe.off(vt['vtable_address_point']-pe.base)+16)
    slot_ok=target==vt['candidate_methods'][4]
    paths=[]
    for st,parse,n in zip(MAP[name]['constructors'],parsers,LENGTHS):
        c=disassemble(path,st,st+0x220); rows=disassemble(path,parse,parse+0x210)
        a=callsites(c,setter); b=callsites(c,refsetter); k=callsites(c,parse)
        call=callsites(rows,reader); size=match(rows,rf'mov DWORD PTR \[esp\+0x8\],0x{n:x}')
        # These immediate values are checked in code, but no field meaning is inferred.
        checks=match(rows,r'cmp (?:edx|eax),0x[12]')
        paths.append({'constructor':hex(st),'setter_calls':a,'reference_setter_calls':b,'parser_calls':k,'parser':hex(parse),'requested_bytes':n,'length_argument':size,'read_calls':call,'candidate_value_checks':checks,'pass':bool(a and b and k and call and size)})
    raw=[]
    for pkg in minelab(data):
        for c in pkg['components']:
            start=c['offset']+88; payload=data[start:start+c['payload']['bytes']]
            raw.append({'id':c['id'],'label':c['label'],'raw_offset_0_matches_control_header':metadata_prefix(payload),'raw_offset_128_matches_control_header':metadata_prefix(payload[128:])})
    return {'file':path.name,'sha256':digest,'copy_32_bytes_pass':copied,'setter_va':hex(setter),'reader_va':hex(reader),'virtual_read_instruction':virtual,'decrypt_vtable_slot_4':hex(target),'slot_matches_prior':slot_ok,'paths':paths,'raw_prefix_probes':raw,'pass':copied and bool(virtual) and slot_ok and all(p['pass'] for p in paths),'limitations':'Static exact-build evidence only. Three request lengths are not necessarily total header sizes; component role assignments are inferred from prior callers. External 32-byte argument meaning and origin unknown. Raw prefix probes only test two offsets for the control metadata pattern; no key or plaintext recovered.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('files',nargs='+',type=Path);p.add_argument('-o',type=Path);a=p.parse_args()
    prior={r['file']:r for r in json.loads(Path('dataflow_trace.json').read_text())};integ={r['file']:r for r in json.loads(Path('integrity_audit.json').read_text())}
    reports=[inspect(f,prior[f.name],integ[f.name]) for f in a.files]; out=json.dumps(reports,indent=2)+'\n'
    if a.o:a.o.write_text(out,encoding='utf-8')
    else:print(out,end='')
    return int(not all(r['pass'] for r in reports))
if __name__=='__main__':raise SystemExit(main())
