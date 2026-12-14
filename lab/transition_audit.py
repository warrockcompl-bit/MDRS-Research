#!/usr/bin/env python3
"""Bounded static state-assignment inventory; no execution or device access."""
import argparse, collections, json, re
from pathlib import Path
from analyze import sha
from crypto_trace import disassemble
from state_audit import STATES

MAP = {'X-TERRA': (0x11f2eb0,0x11fad90), 'EQUINOX': (0x11f2990,0x11fa870)}

def assignments(rows,target):
    result=[]
    for i,(addr,op) in enumerate(rows):
        if op != f'call 0x{target:x}': continue
        for at,prev in reversed(rows[max(0,i-10):i]):
            if prev.startswith(('call ','ret','jmp ','j')): break
            match=re.fullmatch(r'mov DWORD PTR \[esp\],0x([0-9a-f]+)',prev)
            if match:
                state=int(match[1],16)
                if state < len(STATES):
                    result.append({'state':state,'name':STATES[state],'argument_va':hex(at),'call_va':hex(addr)})
                break
    return result

def setter_evidence(rows):
    patterns=('mov eax,DWORD PTR [ecx+0x18]','cmp eax,DWORD PTR [ebp+0x8]', 'mov edx,DWORD PTR [ebp+0x8]', 'mov DWORD PTR [eax+0x18],edx')
    result=[]; pos=0
    for addr,op in rows:
        if pos<len(patterns) and op==patterns[pos]:
            result.append({'va':hex(addr),'instruction':op});pos+=1
    return result if pos==len(patterns) else []

def inspect(path,expected):
    digest=sha(path.read_bytes())
    if digest!=expected: raise ValueError('input hash mismatch')
    keys=[k for k in MAP if k in path.name.upper()]
    if len(keys)!=1: raise ValueError('unsupported build')
    start,end=MAP[keys[0]]
    setter=setter_evidence(disassemble(path,start,start+0x90))
    sites=assignments(disassemble(path,start,end),start)
    counts=dict(sorted(collections.Counter(s['state'] for s in sites).items()))
    return {'file':path.name,'sha256':digest,'setter_va':hex(start),'setter_evidence':setter,'window':[hex(start),hex(end)],'assignments':sites,'counts':counts,'pass':bool(setter) and counts.get(7)==3 and counts.get(8)==1,'limitations':'Bounded linear disassembly with nearby immediate-argument matching; not complete control-flow analysis, not execution frequency or proof of device dependency.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('files',type=Path,nargs='+');p.add_argument('-o',type=Path);a=p.parse_args()
    baseline={r['file']:r['file_stats']['sha256'] for r in json.loads(Path(__file__).with_name('results.json').read_text())}
    out=[inspect(f,baseline[f.name]) for f in a.files]; txt=json.dumps(out,indent=2)+'\n'
    if a.o:a.o.write_text(txt,encoding='utf-8')
    else:print(txt,end='')
    return int(not all(r['pass'] for r in out))
if __name__=='__main__':raise SystemExit(main())
