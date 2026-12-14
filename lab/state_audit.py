#!/usr/bin/env python3
"""Read-only validation of the updater's state-name table and indexed code references."""
import argparse, json, re, struct
from pathlib import Path
from analyze import sha
from catalog_trace import section, relocations
from updater_pe import PE
from crypto_trace import disassemble

STATES=('IDLE','SEARCHING_FOR_DETECTOR','MULTIPLE_DETECTORS_FOUND','SEARCHING_FOR_UPDATES','NO_UPDATES_AVAILABLE','AWAIT_FIRMWARE_SELECTION','DOWNLOADING_FIRMWARE','EXTRACTING_FIRMWARE','INSTALLING_FIRMWARE','SUCCEEDED','CONTINUING_INCOMPLETE_UPDATE','FAILED')

def find_table(raw, base, rel, get_string):
    marker=b'\0IDLE\0SEARCHING_FOR_DETECTOR\0'
    candidates=[]
    for m in re.finditer(re.escape(marker),raw):
        first=base+m.start()+1
        for h in re.finditer(re.escape(struct.pack('<I',first)),raw):
            pos=h.start(); addr=base+pos
            if pos+4*len(STATES)>len(raw) or not all(addr+4*i in rel for i in range(len(STATES))): continue
            try: names=tuple(get_string(v) for (v,) in struct.iter_unpack('<I',raw[pos:pos+4*len(STATES)]))
            except (ValueError,IndexError,UnicodeError,struct.error): continue
            if names==STATES: candidates.append(addr)
    return sorted(set(candidates))

def indexed_refs(code, base, rel, table):
    return [base+m.start()-3 for m in re.finditer(re.escape(struct.pack('<I',table)),code) if m.start()>=3 and base+m.start() in rel and code[m.start()-3:m.start()]==b'\x8b\x04\x85']

def inspect(path, expected):
    data=path.read_bytes(); digest=sha(data)
    if digest!=expected: raise ValueError('input SHA-256 differs from baseline')
    pe=PE(data); r,n=pe.directory(5); off=pe.off(r); rel=relocations(data[off:off+n],pe.base)
    raw,rb=section(pe,'.rdata'); code,cb=section(pe,'.text')
    tables=find_table(raw,rb,rel,lambda va:pe.string(va-pe.base))
    if len(tables)!=1: raise ValueError('ambiguous or absent state table')
    table=tables[0]; refs=[]
    for va in indexed_refs(code,cb,rel,table):
        rows=disassemble(path,va,va+7)
        refs.append({'va':hex(va),'instruction':rows[0][1] if rows else None,'pass':rows==[(va,f'mov eax,DWORD PTR [eax*4+0x{table:x}]')]})
    ui='Connect a device to check for updates'
    return {'file':path.name,'sha256':digest,'table_va':hex(table),'states':dict(enumerate(STATES)), 'indexed_refs':refs,'ui_message_present':ui.encode() in raw,'pass':len(refs)==2 and all(x['pass'] for x in refs) and ui.encode() in raw,'limitations':'Indexed state-name lookup, not a proven transition graph or dynamic trace. Cannot determine whether staging occurs without a connected detector.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('files',type=Path,nargs='+');p.add_argument('-o',type=Path);a=p.parse_args()
    expected={r['file']:r['file_stats']['sha256'] for r in json.loads(Path(__file__).with_name('results.json').read_text())}
    out=[inspect(f,expected[f.name]) for f in a.files]; txt=json.dumps(out,indent=2)+'\n'
    if a.o:a.o.write_text(txt,encoding='utf-8')
    else:print(txt,end='')
    return int(not all(r['pass'] for r in out))
if __name__=='__main__':raise SystemExit(main())
