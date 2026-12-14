#!/usr/bin/env python3
"""Read-only comparison of observed MLB package and component metadata."""
import argparse
import json
from pathlib import Path
from analyze import minelab, sha

CRC_OFFSETS = set(range(16,20)) | set(range(84,88))

def differing_offsets(a, b):
    if len(a) != len(b):
        raise ValueError('length mismatch')
    return [i for i, (x,y) in enumerate(zip(a,b)) if x != y]

def compare_headers(a,b):
    if len(a)!=88 or len(b)!=88:
        raise ValueError('expected 88-byte headers')
    offsets=differing_offsets(a,b)
    return {'differing_offsets':offsets,'only_crc_fields_differ':bool(offsets) and set(offsets)<=CRC_OFFSETS,
            'non_crc_differing_offsets':[i for i in offsets if i not in CRC_OFFSETS]}

def inspect(path):
    data=path.read_bytes()
    packages=minelab(data)
    if len(packages)!=2: raise ValueError('expected two observed packages')
    first,second=packages
    headers=[data[p['offset']:p['offset']+256] for p in packages]
    maps=[{c['id']:c for c in p['components']} for p in packages]
    if any(len(m)!=p['component_count'] for m,p in zip(maps,packages)):raise ValueError('duplicate IDs')
    pairs=[]
    for ident in sorted(maps[0].keys() & maps[1].keys()):
        a,b=(m[ident] for m in maps)
        ha,hb=(data[c['offset']:c['offset']+88] for c in (a,b))
        pairs.append({'id':ident,'labels':[a['label'],b['label']],
                      'same_payload_length':a['payload']['bytes']==b['payload']['bytes'],
                      'same_payload_sha256':a['payload']['sha256']==b['payload']['sha256'],**compare_headers(ha,hb)})
    return {'file':path.name,'sha256':sha(data),'main_header_bytes':256,
            'main_header_differing_offsets':differing_offsets(*headers),
            'main_header_sha256':[sha(h) for h in headers],
            'component_pairs':pairs,'unmatched_ids':sorted(maps[0].keys() ^ maps[1].keys()),
            'limitations':'Metadata comparison only; not a firmware decoder, runtime trace or proof of equivalent hardware.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('files',nargs='+',type=Path);p.add_argument('-o',type=Path);a=p.parse_args()
    output=json.dumps([inspect(f) for f in a.files],indent=2)+'\n'
    if a.o:a.o.write_text(output,encoding='utf-8')
    else:print(output,end='')
if __name__=='__main__':main()
