#!/usr/bin/env python3
"""Read-only exact-build audit of component context and extraction prerequisites."""
import argparse
import json
import re
from pathlib import Path
from analyze import sha
from crypto_trace import disassemble
from dataflow_trace import MAP
from staging_trace import ordered, named_refs
from updater_pe import PE


def context_checks(rows, target, role):
    local, reg = ((0x1d0, 'edi'), (0x200, 'ebx'), (0x1f0, 'ebx'))[role]
    save = ordered(rows, [rf'mov DWORD PTR \[ebp-0x{local:x}\],ecx',
                          rf'mov {reg},DWORD PTR \[ebp-0x{local:x}\]',
                          rf'cmp eax,DWORD PTR \[{reg}\]', r'je 0x[0-9a-f]+'])
    branch = int(save[-1]['instruction'].split()[1], 16) if save else -1
    high = ordered([(a,s) for a,s in rows if a>=branch],
                   [rf'mov eax,DWORD PTR \[{reg}\+0x4\]', 'cmp edx,eax', r'jne 0x[0-9a-f]+']) if save else []
    # Restrict callback search to the final short window before the known constructor.
    calls = [a for a,s in rows if s==f'call 0x{target:x}']
    at = calls[-1] if calls else -1
    tail = [(a,s) for a,s in rows if at-110<=a<=at]
    gate = ordered(tail,[r'mov eax,DWORD PTR \[(?:eax|edi)\+0x24\]',r'call eax',
                         r'mov (?:esi|edi),DWORD PTR \[ebp-0x[0-9a-f]+\]',
                         r'test (?:esi,esi|edi,edi)',r'je 0x[0-9a-f]+',
                         rf'mov eax,DWORD PTR \[ebp-0x{local:x}\]',r'add eax,0x8',
                         r'mov DWORD PTR \[esp\+0x8\],eax',rf'call 0x{target:x}'])
    return {'context_and_low_word':save,'high_word':high,'callback_gate':gate,'pass':bool(save and high and gate)}


def inspect(p, prior):
    data=p.read_bytes(); digest=sha(data)
    if digest!=prior['sha256']: raise ValueError('original input SHA-256 mismatch')
    layout=MAP[prior['extractor']]; pe=PE(data); paths=[]
    for j,role in zip((0,1,3),('control','cpuapp','cpunet')):
        st,at,i=layout['callers'][j]
        rows=disassemble(p,st,at+5)
        check=context_checks(rows,layout['constructors'][i],i)
        paths.append({'role_inferred':role,'start':hex(st),'constructor_call':hex(at),**check})
    # Resolve the diagnostic in the Control Pod error branch; no runtime claims.
    start=0x12109b8 if prior['extractor'].startswith('Tormentor') else 0x1210488
    msg='Misconfiguration: No AuthResponseGenerator for blocks of type'
    refs=named_refs(pe,disassemble(p,start,start+0x150),{msg})
    return {'file':p.name,'sha256':digest,'paths':paths,'auth_diagnostic':refs,
            'pass':all(x['pass'] for x in paths) and bool(refs),
            'limitations':'Bounded static evidence; no full control-flow proof, no runtime execution, no device dependence or origin of context established.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('files',nargs='+',type=Path);p.add_argument('-o',type=Path);a=p.parse_args()
    prior={r['file']:r for r in json.loads(Path('dataflow_trace.json').read_text())}
    out=[inspect(f,prior[f.name]) for f in a.files]; txt=json.dumps(out,indent=2)+'\n'
    if a.o:a.o.write_text(txt,encoding='utf-8')
    else:print(txt,end='')
    return int(not all(r['pass'] for r in out))
if __name__=='__main__':raise SystemExit(main())
