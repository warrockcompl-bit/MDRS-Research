#!/usr/bin/env python3
"""Read-only offline inspector for observed Nokta and Minelab package formats."""
import argparse, collections, hashlib, json, math, struct, zipfile, zlib
from pathlib import Path

MODELS = {13: 'Simplex Ultra', 14: 'Simplex BT', 15: 'Simplex Lite'}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def stats(data):
    n = len(data)
    entropy = -sum((v/n)*math.log2(v/n) for v in collections.Counter(data).values()) if n else 0.0
    return {'bytes': n, 'sha256': sha(data), 'entropy': round(entropy, 7)}

def nokta(data):
    result, offset = [], 0
    while offset < len(data):
        if len(data)-offset < 32: raise ValueError('truncated Nokta header')
        magic, size, crop, model, unit, rev, major, minor = struct.unpack_from('<HII5H', data, offset)
        end = offset+32+size
        if magic != 0x9221 or size == 0 or end > len(data): raise ValueError('invalid Nokta header/length')
        result.append({'offset':offset, 'descriptor':hex(magic), 'model_id':model, 'model':MODELS.get(model,'unknown'), 'device_type':unit, 'revision':rev, 'version':f'{major}.{minor:02d}', 'crop_size':crop, 'uninterpreted_header_tail':data[offset+20:offset+32].hex(), 'payload':stats(data[offset+32:end])})
        offset=end
    if not result: raise ValueError('empty image')
    return result

def minelab(data):
    result, start = [], 0
    while (p:=data.find(b'MLBF',start))>=0:
        start=p+8
        if p+256>len(data) or not data[p+12:p+76].startswith(b'MLBv3 Binary Packager'): continue
        count,size=struct.unpack_from('<II',data,p+4); field76,=struct.unpack_from('<I',data,p+76)
        end=p+size; pos=p+256
        if not 1<=count<=100 or end>len(data) or size<256: raise ValueError('invalid MLBF length/count')
        components=[]
        for _ in range(count):
            if pos+88>end or data[pos:pos+4]!=b'MLBB': raise ValueError('invalid MLBB header')
            n,expected=struct.unpack_from('<II',data,pos+12); nxt=pos+88+n
            if n==0 or nxt>end: raise ValueError('invalid MLBB payload length')
            payload=data[pos+88:nxt]; actual=zlib.crc32(payload,0xffffffff)^0xffffffff
            components.append({'offset':pos,'id':data[pos:pos+12].decode('ascii'),'label':data[pos+20:pos+88].split(b'\0',1)[0].decode('ascii'),'crc32_raw_expected':f'{expected:08x}','crc32_raw_actual':f'{actual:08x}','crc_pass':expected==actual,'payload':stats(payload)})
            pos=nxt
        if pos!=end: raise ValueError('MLBF trailing data')
        result.append({'offset':p,'bytes':size,'component_count':count,'header_field_76':field76,'header_field_188':data[p+188:p+192].hex(),'packager':data[p+12:p+76].split(b'\0',1)[0].decode('ascii'),'components':components});start=end
    if not result: raise ValueError('no supported MLBF packages found')
    return result

def inspect(path):
    data=path.read_bytes(); report={'file':path.name,'file_stats':stats(data)}
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            if z.testzip() is not None: raise ValueError('ZIP CRC failure')
            report['images']=[{'name':i.filename,'records':nokta(z.read(i))} for i in z.infolist() if i.filename.lower().endswith('.bin') and not i.filename.startswith('__MACOSX/')]
            if not report['images']: raise ValueError('no Nokta images')
    elif data.startswith(b'\x21\x92'): report['images']=[{'name':path.name,'records':nokta(data)}]
    else: report['packages']=minelab(data)
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('files',type=Path,nargs='+');parser.add_argument('-o','--output',type=Path);args=parser.parse_args()
    reports=[inspect(p) for p in args.files];out=json.dumps(reports,indent=2,ensure_ascii=True)
    if args.output: args.output.write_text(out+'\n',encoding='utf-8')
    else: print(out)
    return int(any(not c['crc_pass'] for r in reports for p in r.get('packages',[]) for c in p['components']))
if __name__=='__main__': raise SystemExit(main())
