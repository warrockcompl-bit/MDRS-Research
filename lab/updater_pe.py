#!/usr/bin/env python3
"""Read-only PE32 inspection. No execution or device access."""
import argparse, json, re, struct
from pathlib import Path
from analyze import sha, minelab

MARKERS = ('MuppetCommandExchange','GlacierMuppetPasswordGenerator','HidConnectionMechanismFactory','FirmwareUpdateStateMachine','FirmwareImageExtractor','TormentorFirmwareImageExtractor','Platypus2FirmwareImageExtractor','OpenSSL','SHA256 block transform','AES-256-CBC','HidD_GetAttributes','HidD_SetFeature','HidD_GetFeature','TORMENTOR_MODEL_1','TORMENTOR_MODEL_2','PLATYPUS2_MODEL_1','PLATYPUS2_MODEL_2','nRF5340','STM32')
class PE:
    def __init__(self, d):
        self.d=d
        if d[:2]!=b'MZ' or len(d)<64: raise ValueError('not MZ')
        p=self.u32(60)
        if d[p:p+4]!=b'PE\0\0': raise ValueError('not PE')
        self.machine,n,self.timestamp,_,_,opt,_=struct.unpack_from('<HHIIIHH',d,p+4)
        o=p+24
        if self.u16(o)!=0x10b or opt<96: raise ValueError('not supported PE32')
        self.base=self.u32(o+28); self.headers=self.u32(o+60)
        self.dirs=[struct.unpack_from('<II',d,o+96+i*8) for i in range(min(16,self.u32(o+92),(opt-96)//8))]
        self.sections=[]
        for i in range(n):
            name,vs,rva,size,off=struct.unpack_from('<8sIIII',d,o+opt+i*40)
            if size and off+size>len(d): raise ValueError('section outside file')
            self.sections.append(dict(name=name.rstrip(b'\0').decode('ascii'),virtual_size=vs,rva=rva,raw_size=size,offset=off,sha256=sha(d[off:off+size])))
    def u16(self,p): return struct.unpack_from('<H',self.d,p)[0]
    def u32(self,p): return struct.unpack_from('<I',self.d,p)[0]
    def off(self,rva):
        for s in self.sections:
            if s['rva']<=rva<s['rva']+s['raw_size']: return s['offset']+rva-s['rva']
        if 0<=rva<self.headers and rva<len(self.d): return rva
        raise ValueError('unmapped RVA')
    def string(self,rva):
        p=self.off(rva); e=self.d.find(b'\0',p,min(p+4096,len(self.d)))
        if e<0: raise ValueError('unterminated string')
        return self.d[p:e].decode('ascii')
    def directory(self,i): return self.dirs[i] if i<len(self.dirs) else (0,0)
    def exports(self):
        r,n=self.directory(0)
        if not r or not n: return []
        p=self.off(r); count=self.u32(p+24); names=self.off(self.u32(p+32))
        if count>65536: raise ValueError('too many exports')
        return sorted(self.string(self.u32(names+4*i)) for i in range(count))
    def imports(self):
        r,n=self.directory(1); result={}
        if not r or not n: return result
        p=self.off(r)
        for i in range(min(n//20,4096)):
            orig,_,_,name,first=struct.unpack_from('<IIIII',self.d,p+20*i)
            if not any((orig,name,first)): break
            dll=self.string(name); t=self.off(orig or first); items=[]
            for j in range(65536):
                v=self.u32(t+4*j)
                if not v: break
                items.append(f'ordinal:{v&0xffff}' if v&0x80000000 else self.string(v+2))
            else: raise ValueError('unterminated thunk table')
            result[dll]=sorted(items)
        return result

def inspect(path):
    d=path.read_bytes(); pe=PE(d); sec,n=pe.directory(4)
    markers={}
    for marker in MARKERS:
        hits=list(re.finditer(re.escape(marker.encode()),d))
        markers[marker]={'count':len(hits),'first_offset':hits[0].start() if hits else None}
    packages=minelab(d)
    locations=[]
    for p in packages:
        matches=[s['name'] for s in pe.sections if s['offset']<=p['offset'] and p['offset']+p['bytes']<=s['offset']+s['raw_size']]
        locations.append({'offset':p['offset'],'size':p['bytes'],'sections':matches})
    return {'file':path.name,'sha256':sha(d),'machine':hex(pe.machine),'timestamp':pe.timestamp,'sections':pe.sections,'exports':pe.exports(),'imports':pe.imports(),'certificate_table':{'offset':sec,'size':n,'in_bounds':bool(sec and n and sec+n<=len(d))},'markers':markers,'package_locations':locations}

def compare(a,b):
    aa={s['name']:s for s in a['sections']};bb={s['name']:s for s in b['sections']}
    return {'identical_nonempty_sections':[n for n,s in aa.items() if n in bb and s['raw_size']>0 and s['sha256']==bb[n]['sha256']], 'text_virtual_size_difference':aa['.text']['virtual_size']-bb['.text']['virtual_size'], 'identical_imports':a['imports']==b['imports'],'identical_exports':a['exports']==b['exports'],'shared_markers':[k for k in MARKERS if a['markers'][k]['count'] and b['markers'][k]['count']]}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('files',nargs=2,type=Path);p.add_argument('-o',type=Path);args=p.parse_args(); a,b=map(inspect,args.files);out=json.dumps({'files':[a,b],'comparison':compare(a,b)},indent=2)+'\n'
    if args.o: args.o.write_text(out,encoding='utf-8')
    else: print(out,end='')
