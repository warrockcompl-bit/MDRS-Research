#!/usr/bin/env python3
"""Read-only size and statistical screening; no decoding or device access."""
import argparse, collections, json, math, struct, zipfile
from pathlib import Path
from analyze import stats, sha

FLASH = 128 * 1024
LAGS = (1, 16, 32, 64, 128, 256, 512, 1024, 4096)

def distribution(data):
    if not data: raise ValueError('empty sample')
    result = stats(data)
    expected = len(data)/256
    counts = collections.Counter(data)
    result['uniform_chi_square'] = sum((counts[i]-expected)**2/expected for i in range(256))
    result['expected_count_per_bin'] = expected
    return result

def lag_screen(data, lag):
    if not 0 < lag < len(data): raise ValueError('invalid lag')
    n = len(data)-lag
    matches = sum(a == b for a,b in zip(data,data[lag:]))
    expected = n/256
    return {'lag':lag,'pairs':n,'matches':matches,'expected_iid_uniform':expected,
            'z_descriptive':(matches-expected)/math.sqrt(expected*255/256)}

def capacity(payload_size, flash_size=FLASH, reserved=0):
    if payload_size < 0 or not 0 <= reserved < flash_size: raise ValueError('invalid capacity')
    usable = flash_size-reserved
    return {'reserved_bytes_hypothetical':reserved,'usable_bytes':usable,
            'payload_excess_bytes':payload_size-usable,
            'minimum_non_application_fraction_if_all_application_fits':max(0,payload_size-usable)/payload_size if payload_size else 0}

def analyze_image(image, flash_size=FLASH):
    if len(image)<32: raise ValueError('truncated header')
    magic,n=struct.unpack_from('<HI',image)
    if magic!=0x9221 or n!=len(image)-32 or n==0: raise ValueError('expected one complete record')
    payload=image[32:]
    result={'image_sha256':sha(image),'payload':distribution(payload),'flash_bytes_reference':flash_size,
            'capacity_scenarios':[capacity(n,flash_size,r) for r in (0,16384,32768) if r<flash_size],
            'lag_screen':[lag_screen(payload,l) for l in LAGS if l<n],
            'interpretation':'Descriptive statistics only. No inferred boundary, encryption scheme, plaintext or bootloader size.'}
    if n>flash_size and n-flash_size<=flash_size:
        excess=n-flash_size
        result['capacity_boundary_screen']={'offset_in_payload':flash_size,'prefix':distribution(payload[:flash_size]),
          'tail':distribution(payload[flash_size:]),'equal_size_prefix_control':distribution(payload[:excess])}
    return result

def audit(path):
    with zipfile.ZipFile(path) as z:
        bins=[i for i in z.infolist() if i.filename.lower().endswith('.bin') and not i.filename.startswith('__MACOSX/')]
        if len(bins)!=1 or bins[0].file_size>32*1024*1024: raise ValueError('expected one bounded BIN')
        image=z.read(bins[0]); result=analyze_image(image)
        result.update({'package_name':path.name,'package_sha256':sha(path.read_bytes()),'image_name':bins[0].filename})
        return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('package',type=Path);p.add_argument('-o',type=Path);a=p.parse_args()
    out=json.dumps(audit(a.package),indent=2)+'\n'
    if a.o:a.o.write_text(out,encoding='utf-8')
    else:print(out,end='')
