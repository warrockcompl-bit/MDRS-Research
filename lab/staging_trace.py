#!/usr/bin/env python3
"""Read-only, exact-build evidence for firmware staging files and argument origins."""
import argparse,json,re
from pathlib import Path
from analyze import sha
from crypto_trace import disassemble
from dataflow_trace import MAP,rtti_name
from updater_pe import PE


def ordered(rows, patterns):
    """Find ordered instruction witnesses, without assuming consecutive instructions."""
    out=[]; i=0
    for address,ins in rows:
        if i<len(patterns) and re.fullmatch(patterns[i],ins):
            out.append({'va':hex(address),'instruction':ins});i+=1
    return out if i==len(patterns) else []


def origin(rows, call, target):
    if (call,f'call 0x{target:x}') not in rows: return None
    window=[(a,s) for a,s in rows if call-60<=a<call]
    for i,(a,s) in enumerate(window):
        if s!='mov DWORD PTR [esp+0x8],eax' or i==0: continue
        prev=window[i-1][1]
        if prev=='add eax,0x8': kind='context_plus_8'
        elif prev=='add eax,0x10':kind='object_plus_16'
        elif any(x=='mov eax,DWORD PTR [ebp+0x14]' for _,x in window[:i]):kind='forwarded_stack_argument'
        else:continue
        return {'call':hex(call),'kind':kind,'instructions':[{'va':hex(v),'instruction':x} for v,x in window]}
    return None


def named_refs(pe,rows,names):
    out=[]
    for a,s in rows:
        m=re.fullmatch(r'mov DWORD PTR \[esp\],0x([0-9a-f]+)',s)
        if not m:continue
        try: name=pe.string(int(m[1],16)-pe.base)
        except (ValueError,IndexError,UnicodeError):continue
        if name in names:out.append({'va':hex(a),'name':name})
    return out


def types(pe,rows):
    out=[]
    for a,s in rows:
        m=re.fullmatch(r'mov DWORD PTR \[(?:eax|ecx)\],0x([0-9a-f]+)',s)
        if not m:continue
        v=int(m[1],16)
        try:n=rtti_name(pe,v)
        except (ValueError,IndexError,UnicodeError):continue
        out.append({'va':hex(a),'vtable':hex(v),'name':n})
    return out


def inspect(p,prior):
    b=p.read_bytes(); digest=sha(b)
    if digest!=prior['sha256']:raise ValueError('input differs from baseline')
    pe=PE(b); name=prior['extractor']; pro=name.startswith('Tormentor'); m=MAP[name]
    if name not in MAP:raise ValueError('unknown extractor')
    shift=0 if pro else 0x530
    origins=[origin(disassemble(p,start,at+5),at,m['constructors'][i]) for start,at,i in m['callers']]
    tmp=0x11ec1f0 if pro else 0x11ebcd0
    refs=named_refs(pe,disassemble(p,tmp,tmp+0x2b5),{'cp.mbu','/XXXXXX'})+named_refs(pe,disassemble(p,0x11d8300,0x11d878f),{'cpuapp.upd','cpunet.upd','/XXXXXX'})
    tt=types(pe,disassemble(p,0xe70be0,0xe70ca0))
    st=0x121d550 if pro else 0x121d090
    sk=types(pe,disassemble(p,st,st+0x2a)); sv=next(x for x in sk if 'SkipHeaderDataSource' in x['name']); v=int(sv['vtable'],16)
    method=pe.u32(pe.off(v-pe.base)+0x10)
    delegate=ordered(disassemble(p,method,method+0x70),[r'mov ecx,DWORD PTR \[ecx\+0x8\]',r'mov eax,DWORD PTR \[eax\+0x10\]',r'jmp eax'])
    filector=0x122c2c0 if pro else 0x122be00; ft=types(pe,disassemble(p,filector,filector+0xc3))
    loop=disassemble(p,0x12105e6-shift,0x12107df-shift)
    write=0x131f860 if pro else 0x131f3a0
    flow=ordered(loop,[rf'call 0x{filector:x}',r'mov DWORD PTR \[esp\],0x2',r'mov DWORD PTR \[esp\+0x4\],0x1000',r'call eax',r'mov DWORD PTR \[esp\+0x4\],esi',r'mov DWORD PTR \[esp\+0x8\],edi',rf'call 0x{write:x}',r'mov eax,DWORD PTR \[eax\+0x10\]',rf'jmp 0x{0x12106a2-shift:x}'])
    branch=disassemble(p,0x1210aed-shift,0x1210b88-shift)
    wrap=ordered(branch,[r'mov eax,DWORD PTR \[ebp-0x14c\]',r'mov DWORD PTR \[ebp-0x16c\],eax',r'mov eax,DWORD PTR \[ebp-0x148\]',r'mov DWORD PTR \[ebp-0x168\],eax',r'lea eax,\[ebp-0x16c\]',r'mov DWORD PTR \[esp\+0x4\],eax',rf'call 0x{st:x}'])
    checks={'six_argument_origins':all(origins),'three_file_names':{'cp.mbu','cpuapp.upd','cpunet.upd'}<=set(x['name'] for x in refs),'qt_temporary_file':any(x['name']=='14QTemporaryFile' for x in tt),'qt_file':any(x['name']=='5QFile' for x in ft),'skip_header_wrapper':bool(wrap and delegate),'bounded_file_loop':bool(flow)}
    return {'file':p.name,'sha256':digest,'argument_origins':origins,'staging_names':refs,'temporary_file_types':tt,'file_types':ft,'skip_header_type':sv,'skip_header_dispatch':delegate,'wrapper_branch':wrap,'file_loop':flow,'checks':checks,'pass':all(checks.values()),'limitations':'Static exact-build evidence. Output file contents, plaintext status, runtime branch reachability, ultimate 32-byte parameter origin and physical device compatibility are unverified. No executable run or file extraction performed.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('files',nargs='+',type=Path);p.add_argument('-o',type=Path);a=p.parse_args()
    old={r['file']:r for r in json.loads(Path('dataflow_trace.json').read_text())}
    out=[inspect(f,old[f.name]) for f in a.files]; s=json.dumps(out,indent=2)+'\n'
    if a.o:a.o.write_text(s,encoding='utf-8')
    else:print(s,end='')
    return int(not all(r['pass'] for r in out))
if __name__=='__main__':raise SystemExit(main())
