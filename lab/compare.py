#!/usr/bin/env python3
"""Read-only comparison of validated firmware components; never writes firmware."""
import argparse, itertools, json, math, zipfile
from pathlib import Path
from analyze import nokta, minelab, sha


def collect(path):
    data = path.read_bytes()
    result = []
    def add_nokta(name, image):
        for record in nokta(image):
            start = record['offset'] + 32
            size = record['payload']['bytes']
            key = f"nokta:{record['device_type']}"
            meta = {k:record[k] for k in ('model_id','revision','version','uninterpreted_header_tail')}
            result.append((key, f'{path.name}:{name}@{start}', meta, image[start:start+size]))
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            if archive.testzip() is not None:
                raise ValueError('ZIP CRC failure')
            for member in archive.infolist():
                if member.filename.lower().endswith('.bin') and not member.filename.startswith('__MACOSX/'):
                    add_nokta(member.filename, archive.read(member))
    elif data.startswith(b'\x21\x92'):
        add_nokta(path.name, data)
    else:
        for package in minelab(data):
            for c in package['components']:
                if not c['crc_pass']:
                    raise ValueError(f"invalid component CRC: {c['label']}")
                start = c['offset'] + 88
                result.append(('minelab:'+c['id'], f'{path.name}@{start}', {'label':c['label']}, data[start:start+c['payload']['bytes']]))
    if not result:
        raise ValueError(f'no supported images: {path}')
    return result


def metrics(a, b):
    n = min(len(a),len(b))
    if not n:
        raise ValueError('empty payload')
    matches = sum(x == y for x,y in zip(a,b))
    expected = n / 256
    sd = math.sqrt(n*(1/256)*(255/256))
    blocks = n//16
    aligned = sum(a[i:i+16] == b[i:i+16] for i in range(0,blocks*16,16))
    return {'length_a':len(a),'length_b':len(b),'overlap_bytes':n,
            'identical_payload':a==b,'sha256_a':sha(a),'sha256_b':sha(b),
            'matching_bytes':matches,'matching_pct':round(100*matches/n,6),
            'iid_uniform_expected_matches':round(expected,3),
            'iid_uniform_z_score':round((matches-expected)/sd,4),
            'aligned_16b_blocks_compared':blocks,'aligned_16b_blocks_equal':aligned,
            'common_prefix_bytes':next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),n)}


def compare(paths):
    images = [item for path in paths for item in collect(path)]
    pairs = []
    for a,b in itertools.combinations(images,2):
        if a[0] != b[0]:
            continue
        pairs.append({'group':a[0],'source_a':a[1],'source_b':b[1],
                      'metadata_a':a[2],'metadata_b':b[2],**metrics(a[3],b[3])})
    return {'notes':'Groups are matching component IDs (Minelab) or device types (Nokta), not proof of hardware compatibility. IID uniform baseline is descriptive, not proof of encryption. Unequal lengths use overlapping bytes only.',
            'components':len(images),'pairs':pairs,
            'groups':sorted(set(x[0] for x in images))}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('files',type=Path,nargs='+');p.add_argument('-o','--output',type=Path)
    a=p.parse_args();out=json.dumps(compare(a.files),indent=2)+'\n'
    if a.output: a.output.write_text(out,encoding='utf-8')
    else: print(out,end='')

if __name__=='__main__': main()
