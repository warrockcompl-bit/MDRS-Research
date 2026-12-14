#!/usr/bin/env python3
"""Bounded offline ZIP inventory. Never extracts to disk or runs vendor code."""
import argparse
import hashlib
import io
import json
import struct
import zipfile
from pathlib import Path
from analyze import nokta

MAX_FILE = 128 * 1024**2
MAX_TOTAL = 256 * 1024**2
MAX_ENTRIES = 4096
MAX_DEPTH = 2


def classify(data):
    if data.startswith(b'MZ') and len(data) >= 64:
        offset = struct.unpack_from('<I', data, 60)[0]
        if offset + 26 <= len(data) and data[offset:offset+4] == b'PE\0\0':
            machine = struct.unpack_from('<H', data, offset+4)[0]
            return 'PE', {0x14c:'x86',0x8664:'x64',0xaa64:'ARM64'}.get(machine, hex(machine))
    magic = data[:4]
    if magic in (b'\xfe\xed\xfa\xce',b'\xce\xfa\xed\xfe',b'\xfe\xed\xfa\xcf',b'\xcf\xfa\xed\xfe',b'\xca\xfe\xba\xbe',b'\xbe\xba\xfe\xca',b'\xca\xfe\xba\xbf',b'\xbf\xba\xfe\xca'):
        return 'Mach-O or universal candidate', None
    if data.startswith(b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'): return 'OLE compound', None
    if data.startswith(b'\x7fELF'): return 'ELF', None
    if data.startswith(b'MSCF'): return 'CAB', None
    if data.startswith(b'xar!'): return 'XAR package', None
    if magic in (b'\x00\x05\x16\x07',b'\x00\x05\x16\x00'): return 'AppleDouble/AppleSingle metadata candidate', None
    if zipfile.is_zipfile(io.BytesIO(data)): return 'ZIP', None
    if data.startswith(b'\x21\x92'): return 'Nokta candidate', None
    return 'unknown', None


def inventory(path):
    path = Path(path)
    if path.stat().st_size > MAX_FILE: raise ValueError('input size limit')
    raw = path.read_bytes()
    entries = []
    total = 0
    count = 0
    complete = True

    def scan(blob, parents, depth):
        nonlocal total, count, complete
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            infos = z.infolist()
            count += len(infos)
            if count > MAX_ENTRIES: raise ValueError('entry count limit')
            names = [i.filename for i in infos]
            if len(names) != len(set(names)): raise ValueError('duplicate ZIP member')
            for i in infos:
                if i.is_dir(): continue
                if i.flag_bits & 1: raise ValueError('encrypted ZIP member')
                total += i.file_size
                if i.file_size > MAX_FILE or total > MAX_TOTAL: raise ValueError('expanded size limit')
                with z.open(i) as stream:
                    data = stream.read(i.file_size+1)
                if len(data) != i.file_size: raise ValueError('ZIP member length mismatch')
                kind, arch = classify(data)
                item = {'path': parents+[i.filename], 'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'kind':kind,'architecture':arch}
                if kind == 'Nokta candidate':
                    try:
                        item['records'] = nokta(data)
                        item['kind'] = 'Nokta parsed envelope'
                    except ValueError as e: item['parse_error'] = str(e)
                entries.append(item)
                if kind == 'ZIP':
                    if depth < MAX_DEPTH: scan(data, item['path'],depth+1)
                    else:
                        item['nested_scan'] = 'depth limit'
                        complete = False
    scan(raw,[],0)
    return {'file':path.name,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'zip_entries':count,'expanded_bytes':total,'zip_scan_complete_within_scope':complete,'entries':entries,'scope':'ZIP members only, including bounded nested ZIPs. MSI/CAB/XAR/PE internal data not unpacked. Format and CRC checks do not establish vendor authenticity.'}


def compare(a,b):
    def by_hash(report):
        result={}
        for item in report['entries']:
            result.setdefault(item['sha256'],[]).append(item['path'])
        return result
    aa,bb=map(by_hash,(a,b))
    return {'identical_member_hashes':[{'sha256':h,'a':aa[h],'b':bb[h]} for h in sorted(aa.keys() & bb.keys())], 'unique_hashes_a':len(aa.keys()-bb.keys()),'unique_hashes_b':len(bb.keys()-aa.keys())}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archives',nargs='+',type=Path);p.add_argument('-o',type=Path);a=p.parse_args()
    reports=[inventory(x) for x in a.archives]
    result={'inventories':reports,'comparisons':[{'a':x['file'],'b':y['file'],**compare(x,y)} for i,x in enumerate(reports) for y in reports[i+1:]]}
    s=json.dumps(result,indent=2)+'\n'
    if a.o:a.o.write_text(s,encoding='utf-8')
    else: print(s,end='')
if __name__=='__main__':main()
