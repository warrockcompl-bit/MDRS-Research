#!/usr/bin/env python3
"""Read-only audit of CRC tables and metadata validation branches in exact builds."""
import argparse,json,re,struct,zlib
from pathlib import Path
from analyze import sha
from crypto_trace import disassemble
from updater_pe import PE
from metadata_trace import LAYOUT
from dataflow_trace import MAP
from staging_trace import ordered

ROLES=('Control Pod','CPUAPP','CPUNET')
FIELDS=(17,49,36)
FLAGS=(0x28,0x48,0x38)

def crc_table():
    out=[]
    for i in range(256):
        x=i
        for _ in range(8): x=(x>>1)^(0xedb88320 if x&1 else 0)
        out.append(x)
    return tuple(out)

def raw_crc(data):
    return zlib.crc32(data,0xffffffff)^0xffffffff

def validate_prefix(data, n):
    """Validate only a candidate plaintext header's CRC, not its semantics."""
    if n not in (21,53,40) or len(data)!=n: return False
    return raw_crc(data[:-4])==int.from_bytes(data[-4:],'big')

def parser_evidence(pe,rows,index):
    offset=FIELDS[index]; flag=FLAGS[index]
    # Identify actual table operand; compare the full 256-entry table.
    matches=[]
    for a,s in rows:
        m=re.fullmatch(r'xor (?:edx|eax),DWORD PTR \[(?:eax|ecx)\*4\+0x([0-9a-f]+)\]',s)
        if m:
            va=int(m[1],16); off=pe.off(va-pe.base)
            matches.append({'instruction_va':hex(a),'table_va':hex(va),'table_matches':struct.unpack_from('<256I',pe.d,off)==crc_table()})
    reg='esi' if index!=1 else 'ebx'
    # The input bytes are assembled in BE order; preserve instruction witnesses.
    reads=ordered(rows,[rf'movzx (?:ebx|esi),BYTE PTR \[{reg}\+0x{offset:x}\]',*[rf'movzx (?:eax|edx),BYTE PTR \[{reg}\+0x{offset+i:x}\]' for i in range(1,4)]])
    compare_pat=(r'cmp edx,ebx',r'cmp esi,eax',r'cmp eax,ebx')[index]
    flow=ordered(rows,[(r'xor edx,edx' if index==0 else r'xor eax,eax'),r'shr (?:edx|eax),0x8',r'xor (?:edx|eax),DWORD PTR \[(?:eax|ecx)\*4\+0x[0-9a-f]+\]',compare_pat,r'jne 0x[0-9a-f]+',rf'mov BYTE PTR \[eax\+0x{flag:x}\],0x1'])
    bounds=ordered(rows,([r'lea esi,\[esi\+0x11\]'] if index==0 else [r'lea edi,\[ecx-0x4\]']))
    return {'role_inferred':ROLES[index],'header_bytes':offset+4,'crc_offset':offset,'crc_table_refs':matches,'field_reads':reads,'crc_loop_and_success_flag':flow,'bound_witness':bounds,'pass':bool(matches and all(x['table_matches'] for x in matches) and reads and flow and bounds)}

def inspect(path,prior):
    data=path.read_bytes(); digest=sha(data)
    if digest!=prior['sha256']: raise ValueError('input changed')
    name=prior['extractor']; pe=PE(data); parsers=LAYOUT[name][3]
    result=[parser_evidence(pe,disassemble(path,a,a+length),i) for i,(a,length) in enumerate(zip(parsers,(0x210,0x340,0x240)))]
    # Control metadata success flag at constructor output+0x28 -> caller stack.
    ctor=MAP[name]['constructors'][0]; call=MAP[name]['callers'][0][1]
    ctor_rows=disassemble(path,ctor,ctor+0x220)
    init=ordered(ctor_rows,[r'mov BYTE PTR \[eax\+0x28\],0x0',rf'call 0x{parsers[0]:x}'])
    # ECX is the output pointer; use the known function entry.
    caller=disassemble(path,MAP[name]['callers'][0][0],call+0x76)
    branch=ordered(caller,[r'lea ecx,\[ebp-0x154\]',rf'call 0x{ctor:x}',r'cmp BYTE PTR \[ebp-0x12c\],0x0',r'jne 0x[0-9a-f]+',r'test ebx,ebx',r'je 0x[0-9a-f]+'])
    return {'file':path.name,'sha256':digest,'parsers':result,'control_flag_initialization':init,'control_flag_consumer':branch,'pass':all(p['pass'] for p in result) and bool(init and branch),'limitations':'Static exact-build checks. CRC table and branch verified, no actual decrypted metadata validated. CPU component roles inferred. No executable run, device contact or plaintext recovery.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('files',nargs='+',type=Path);p.add_argument('-o',type=Path);a=p.parse_args()
    prior={r['file']:r for r in json.loads(Path('dataflow_trace.json').read_text())}
    out=[inspect(f,prior[f.name]) for f in a.files];s=json.dumps(out,indent=2)+'\n'
    if a.o:a.o.write_text(s,encoding='utf-8')
    else:print(s,end='')
    return int(not all(r['pass'] for r in out))
if __name__=='__main__':raise SystemExit(main())
