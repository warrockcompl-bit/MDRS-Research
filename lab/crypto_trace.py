#!/usr/bin/env python3
"""Static, read-only audit of SHA-256 and block operations in MLBv3 data sources."""
import argparse
import json
import re
import subprocess
from pathlib import Path
from analyze import sha

IV = (0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
      0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19)


def instructions(output):
    return [(int(m[1], 16), ' '.join(m[2].split())) for line in output.splitlines()
            if (m := re.match(r'^\s*([0-9a-f]+):\s+(.+)$', line))]


def disassemble(path, start, end):
    if not 0 < end-start <= 65536:
        raise ValueError('invalid disassembly window')
    return instructions(subprocess.run(
        ['objdump', '-d', '-Mintel', '--no-show-raw-insn',
         f'--start-address={start}', f'--stop-address={end}', str(path)],
        check=True, capture_output=True, text=True, timeout=15).stdout)


def evidence(rows, pattern):
    return [{'va': hex(a), 'instruction': s} for a,s in rows if re.search(pattern,s)]


def sha_iv(rows):
    return {f'{v:08x}': evidence(rows, rf'^mov .*?,0x{v:x}$') for v in IV}


def calls(rows):
    return {int(m[1], 16) for _,s in rows if (m := re.fullmatch(r'call 0x([0-9a-f]+)',s))}


def inspect(path, prior):
    # Reuse prior RTTI findings only for byte-identical input.
    digest = sha(path.read_bytes())
    if digest != prior['sha256']:
        raise ValueError('input SHA-256 differs from prior RTTI audit')
    candidates = prior['crypto_evidence']['decrypt_rtti_candidates']
    if len(candidates) != 1:
        raise ValueError('ambiguous DecryptDataSource vtable')
    m = candidates[0]['candidate_methods']
    header = disassemble(path,m[2],m[4])
    block = disassemble(path,m[4],m[1])
    # Shared direct-call targets, confirmed using SHA-256 transform indicators.
    targets=[]
    for addr in sorted(calls(header)&calls(block)):
        code=disassemble(path,addr,addr+0x160)
        k=evidence(code,r'^mov .*?,0x428a2f98$')
        swap=evidence(code,r'^bswap ')
        if k and swap:
            targets.append({'va':hex(addr),'first_round_constant':k,'byte_swap':swap})
    out={'file':path.name,'sha256':digest,
         'header_window':[hex(m[2]),hex(m[4])], 'block_window':[hex(m[4]),hex(m[1])],
         'header_iv':sha_iv(header),'block_iv':sha_iv(block),
         'header_128_argument':evidence(header,r'^mov DWORD PTR \[esp\+0x8\],0x80$'),
         'header_128_result_check':evidence(header,r'^cmp eax,0x80$'),
         'block_32_argument':evidence(block,r'^mov DWORD PTR \[esp\+0x4\],0x20$'),
         'block_xor':evidence(block,r'^xor dl,BYTE PTR \[ecx\+eax\*1\+0xd1\]$'),
         'block_loop_bound':evidence(block,r'^cmp eax,0x20$'),
         'counter_increment':evidence(block,r'^add BYTE PTR \[edx\],0x1$'),
         'shared_sha_transform_candidates':targets,
         'limitations':'Bounded static disassembly only. No confirmed runtime path from bundled MLBB payloads, no plaintext or key recovery, no cipher compatibility claim.'}
    out['pass']=all(out['header_iv'].values()) and all(out['block_iv'].values()) and all(out[k] for k in ('header_128_argument','header_128_result_check','block_32_argument','block_xor','block_loop_bound','counter_increment','shared_sha_transform_candidates'))
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('files',type=Path,nargs='+'); p.add_argument('--prior',type=Path,default=Path('integrity_audit.json')); p.add_argument('-o',type=Path)
    a=p.parse_args(); prior={r['file']:r for r in json.loads(a.prior.read_text())}
    reports=[inspect(f,prior[f.name]) for f in a.files]
    out=json.dumps(reports,indent=2)+'\n'
    if a.o: a.o.write_text(out)
    else: print(out,end='')
    return int(not all(r['pass'] for r in reports))

if __name__=='__main__': raise SystemExit(main())
