#!/usr/bin/env python3
"""Read-only audit of observed MLBv3 header CRCs and crypto-class evidence."""
import argparse
import json
import re
import struct
import subprocess
import zlib
from pathlib import Path

from analyze import minelab, sha
from updater_pe import PE

CLASSES = ('FileSource', 'QFileSource', 'RawBlockDataSource', 'SkipHeaderDataSource',
           'DecryptDataSource', 'AuthResponseGenerator', 'MlbBlock')
MESSAGES = ('Unable to read crypto header block from input source.',
            'Unable to read crypto header block.', 'Main Header CRC Invalid',
            'Block header CRC invalid.', 'Block data CRC invalid.')


def raw_crc(data):
    return zlib.crc32(data, 0xffffffff) ^ 0xffffffff


def header_crc(data, offset, length):
    if offset < 0 or length < 0 or offset + length + 4 > len(data):
        raise ValueError('header CRC outside file')
    expected = struct.unpack_from('<I', data, offset + length)[0]
    actual = raw_crc(data[offset:offset + length])
    return {'offset': offset, 'covered_bytes': length, 'expected': f'{expected:08x}',
            'actual': f'{actual:08x}', 'pass': expected == actual}


def package_integrity(data):
    out = []
    for pack in minelab(data):
        out.append({'offset': pack['offset'],
                    'main_header_crc': header_crc(data, pack['offset'], 188),
                    'components': [{'id': c['id'],
                                    'header_crc': header_crc(data, c['offset'], 84),
                                    'payload_crc_pass': c['crc_pass']}
                                   for c in pack['components']]})
    return out


def section(pe, name):
    s = next(s for s in pe.sections if s['name'] == name)
    return pe.d[s['offset']:s['offset'] + s['virtual_size']], pe.base + s['rva']


def pointer_refs(data, base, address, aligned=False):
    return [base + m.start() for m in re.finditer(re.escape(struct.pack('<I', address)), data)
            if not aligned or (base + m.start()) % 4 == 0]


def crypto_evidence(pe, path):
    r, rv = section(pe, '.rdata'); t, tv = section(pe, '.text')
    classes = {name: [] for name in CLASSES}
    for name in CLASSES:
        needle = f'N4mlsw5mlbv3{len(name)}{name}E'.encode() + b'\0'
        classes[name] = [rv + m.start() for m in re.finditer(re.escape(needle), r)]
    candidates = []
    def u32(address):
        return struct.unpack_from('<I', r, address-rv)[0]
    for name_va in classes['DecryptDataSource']:
        for ref in pointer_refs(r, rv, name_va, True):
            if ref < rv + 4:
                continue
            for ti_ref in pointer_refs(r, rv, ref - 4, True):
                if ti_ref < rv + 4 or ti_ref + 8 > rv + len(r) or u32(ti_ref - 4) != 0:
                    continue
                methods = []
                for p in range(ti_ref + 4, min(ti_ref + 68, rv + len(r)-3), 4):
                    v = u32(p)
                    if not tv <= v < tv + len(t):
                        break
                    methods.append(v)
                if len(methods) >= 5:
                    addr = ti_ref + 4
                    candidates.append({'vtable_address_point': addr, 'typeinfo': ref-4,
                                       'candidate_methods': methods,
                                       'code_pointer_occurrences': pointer_refs(t, tv, addr)})
    messages = {}
    for msg in MESSAGES:
        hits = [rv + m.start() for m in re.finditer(re.escape(msg.encode()+b'\0'), r)]
        messages[msg] = [{'string_va': v, 'code_pointer_occurrences': pointer_refs(t,tv,v)} for v in hits]
    # Bound the disassembly by known candidate method entry points, not a claimed complete function.
    disassembly = {'available': False, 'crypto_message_instruction_refs': []}
    if len(candidates) == 1:
        m = candidates[0]['candidate_methods']; start, end = m[2], m[4]
        if 0 < end-start <= 65536:
            try:
                run = subprocess.run(['objdump','-d','-Mintel','--no-show-raw-insn',
                                      f'--start-address={start}',f'--stop-address={end}',str(path)],
                                     capture_output=True,text=True,timeout=15,check=True)
                disassembly = {'available': True, 'start': start, 'end_exclusive': end,
                               'crypto_message_instruction_refs': []}
                for msg in MESSAGES[:2]:
                    for entry in messages[msg]:
                        v = entry['string_va']
                        for line in run.stdout.splitlines():
                            match = re.match(r'^\s*([0-9a-f]+):\s+mov\s+.*?,0x([0-9a-f]+)\s*$', line)
                            if match and int(match[2],16)==v:
                                disassembly['crypto_message_instruction_refs'].append(
                                    {'message':msg,'instruction_va':int(match[1],16),'string_va':v})
            except (FileNotFoundError, subprocess.SubprocessError):
                pass
    return {'classes':classes, 'decrypt_rtti_candidates':candidates,
            'messages':messages,'disassembly':disassembly,
            'limitations':'Static RTTI and pointer evidence; no runtime reachability, payload type, key or cipher established.'}


def inspect(path):
    data=path.read_bytes()
    return {'file':path.name,'sha256':sha(data),'packages':package_integrity(data),
            'crypto_evidence':crypto_evidence(PE(data),path)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('files',nargs='+',type=Path);p.add_argument('-o',type=Path)
    a=p.parse_args(); reports=[inspect(f) for f in a.files]
    out=json.dumps(reports,indent=2)+'\n'
    if a.o:a.o.write_text(out,encoding='utf-8')
    else:print(out,end='')
    return int(any(not pack['main_header_crc']['pass'] or any(not c['header_crc']['pass'] or not c['payload_crc_pass'] for c in pack['components']) for r in reports for pack in r['packages']))

if __name__=='__main__':raise SystemExit(main())
