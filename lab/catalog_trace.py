#!/usr/bin/env python3
"""Read-only, relocation-backed catalog string references and bounded alias trace."""
import argparse
import json
import re
import struct
from pathlib import Path
from analyze import sha
from updater_pe import PE
from crypto_trace import disassemble

FIELDS = ('firmware_file_catalog.json', 'firmwareMd5Checksum',
          'compatibleControlPodHardwareVersion', 'controlPodVersion',
          'auroraHardwareVersion', 'mbuBlockIndex', 'cpuAppBlockIndex', 'cpuNetBlockIndex')
ALIASES = ('x-terra_pro', 'speculativeXTerraPro', 'x-terra_pro_2', 'speculativeXTerraPro2')


def relocations(data, base):
    """Decode PE32 HIGHLOW relocation operands; reject malformed blocks."""
    out = set(); pos = 0
    while pos < len(data):
        if len(data)-pos < 8:
            raise ValueError('truncated relocation block')
        page, size = struct.unpack_from('<II', data, pos)
        if size < 8 or size % 2 or pos+size > len(data):
            raise ValueError('invalid relocation block size')
        for (entry,) in struct.iter_unpack('<H', data[pos+8:pos+size]):
            if entry >> 12 == 3:
                out.add(base+page+(entry & 4095))
        pos += size
    return out


def mov_stack_refs(code, base, target, relocated):
    """Only observed MOV [esp+disp], imm32 forms, with HIGHLOW operand relocation."""
    out = []
    for m in re.finditer(re.escape(struct.pack('<I', target)), code):
        p = m.start()
        if base+p not in relocated:
            continue
        if p >= 3 and code[p-3:p] == b'\xc7\x04\x24':
            start = p-3; disp = 0
        elif p >= 4 and code[p-4:p-1] == b'\xc7\x44\x24':
            start = p-4; disp = code[p-1]
        else:
            continue
        out.append({'instruction_va':hex(base+start), 'operand_va':hex(base+p), 'string_va':hex(target), 'stack_displacement':disp})
    return out


def section(pe, name):
    s = next(s for s in pe.sections if s['name'] == name)
    return pe.d[s['offset']:s['offset']+s['raw_size']], pe.base+s['rva']


def references(raw, raw_base, code, code_base, relocated, label):
    results = []
    for m in re.finditer(re.escape(label.encode())+b'\x00', raw):
        # Avoid suffixes of another name.
        if m.start() and raw[m.start()-1] != 0:
            continue
        results.extend(mov_stack_refs(code, code_base, raw_base+m.start(), relocated))
    return results


def alias_trace(path, pe):
    # Exact original PRO binary only, checked against results.json by inspect().
    rows = dict(disassemble(path, 0x13ea490, 0x13ea599))
    layout = [(0x13ea4ad,0x13ea4c2,0x13ea4c9,0x13ea4cb,0x16),
              (0x13ea4fa,0x13ea50f,0x13ea516,0x13ea4cb,0x16),
              (0x13ea52a,0x13ea53f,0x13ea546,0x13ea548,0x17),
              (0x13ea572,0x13ea587,0x13ea58e,0x13ea548,0x17)]
    out = []
    for label,(load,call,branch,assign,value) in zip(ALIASES,layout):
        m = re.fullmatch(r'mov DWORD PTR \[esp\+0x8\],0x([0-9a-f]+)',rows.get(load,''))
        ok = bool(m and pe.string(int(m[1],16)-pe.base)==label and
                  rows.get(call)=='call 0x1286f70' and
                  rows.get(branch)=={0x13ea4c9:'jne 0x13ea4e8',0x13ea516:'je 0x13ea4cb',0x13ea546:'jne 0x13ea560',0x13ea58e:'je 0x13ea548'}[branch] and
                  rows.get(assign)==f'mov DWORD PTR [ebx],0x{value:x}' and
                  rows.get(call+5)=='test eax,eax')
        out.append({'alias':label,'assigned_value':value,'load_va':hex(load),'comparison_call_va':hex(call),'branch':rows.get(branch),'assignment_va':hex(assign),'pass':ok})
    return out


def inspect(path, expected):
    data=path.read_bytes(); digest=sha(data)
    if digest!=expected: raise ValueError('input SHA-256 differs from baseline')
    pe=PE(data); r,n=pe.directory(5); off=pe.off(r)
    rel=relocations(data[off:off+n],pe.base)
    raw,rb=section(pe,'.rdata'); code,cb=section(pe,'.text')
    refs={s:references(raw,rb,code,cb,rel,s) for s in FIELDS+ALIASES}
    quoted={s:{enc:data.count(('"'+s+'"').encode(enc)) for enc in ('ascii','utf-16le')} for s in FIELDS[1:]}
    return {'file':path.name,'sha256':digest,'catalog_refs':{s:refs[s] for s in FIELDS},
            'alias_refs':{s:refs[s] for s in ALIASES},'quoted_field_counts':quoted,
            'alias_trace':alias_trace(path,pe) if 'X-TERRA PRO' in path.name else None,
            'limitations':'Relocation-backed MOV encodings support static references, not reachability. Alias trace uses exact original PRO instruction addresses and does not identify Elite. Quoted text search cannot exclude compressed or external catalogs.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('files',nargs='+',type=Path);p.add_argument('-o',type=Path);a=p.parse_args()
    baseline={r['file']:r['file_stats']['sha256'] for r in json.loads(Path(__file__).with_name('results.json').read_text())}
    report=[inspect(f,baseline[f.name]) for f in a.files]
    out=json.dumps(report,indent=2)+'\n'
    if a.o:a.o.write_text(out,encoding='utf-8')
    else:print(out,end='')
    return int(any(not all(x['pass'] for x in (r['alias_trace'] or [])) for r in report))

if __name__=='__main__':raise SystemExit(main())
