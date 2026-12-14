#!/usr/bin/env python3
"""Offline resource and Authenticode audit for the observed PE32 layout."""
import argparse, hashlib, json, re, struct, subprocess
from pathlib import Path
from updater_pe import PE
from analyze import sha, minelab

def resources(pe):
    d=pe.d; rva,n=pe.directory(2); base=pe.off(rva); out=[]
    def bound(p,k):
        if p<0 or k<0 or p+k>n or base+p+k>len(d): raise ValueError('resource out of bounds')
        return base+p
    def walk(p,keys,anc):
        if p in anc or len(keys)>3: raise ValueError('resource tree cycle/depth')
        o=bound(p,16); named,ids=struct.unpack_from('<HH',d,o+12)
        bound(p+16,8*(named+ids))
        for i in range(named+ids):
            k,v=struct.unpack_from('<II',d,o+16+i*8)
            if k&0x80000000:
                s=k&0x7fffffff; ln=pe.u16(bound(s,2)); a=bound(s+2,2*ln); k=d[a:a+2*ln].decode('utf-16le')
            if v&0x80000000: walk(v&0x7fffffff,keys+[k],anc|{p})
            else:
                r,size,cp,_=struct.unpack_from('<IIII',d,bound(v,16)); a=pe.off(r)
                if a+size>len(d): raise ValueError('resource data truncated')
                b=d[a:a+size]; entry={'path':keys+[k],'offset':a,'size':size,'sha256':sha(b)}
                if b.startswith(b'MLBF'):
                    packs=minelab(b)
                    if len(packs)!=1 or packs[0]['offset']!=0 or packs[0]['bytes']!=size: raise ValueError('resource/package mismatch')
                    entry['components']=[{'id':c['id'],'label':c['label'],'crc_pass':c['crc_pass']} for c in packs[0]['components']]
                out.append(entry)
    walk(0,[],set()); return out

def tlv(d,p=0):
    if p+2>len(d): raise ValueError('truncated DER')
    tag,n=d[p:p+2]; p+=2
    if n&128:
        k=n&127
        if not 1<=k<=4 or p+k>len(d): raise ValueError('unsupported DER length')
        n=int.from_bytes(d[p:p+k],'big');p+=k
    if p+n>len(d): raise ValueError('truncated DER content')
    return tag,d[p:p+n],p+n

def children(d):
    p=0; out=[]
    while p<len(d):
        t,v,p=tlv(d,p);out.append((t,v))
    return out

def authenticode_digest(pe,algorithm):
    # This contiguous-layout implementation is deliberately restricted to these PEs.
    d=pe.d; o=pe.u32(60)+24; c,n=pe.directory(4)
    if not c or c+n!=len(d) or o+136>pe.headers: raise ValueError('unsupported certificate layout')
    cursor=pe.headers
    for s in sorted((s for s in pe.sections if s['raw_size']),key=lambda s:s['offset']):
        if s['offset']!=cursor: raise ValueError('noncontiguous PE sections')
        cursor+=s['raw_size']
    if cursor>c: raise ValueError('certificate overlaps sections')
    h=hashlib.new(algorithm)
    for b in (d[:o+64],d[o+68:o+128],d[o+136:c]): h.update(b)
    return h.hexdigest()

def signed_digest(der):
    # PKCS#7 SignedData -> SpcIndirectDataContent -> DigestInfo.
    top=children(tlv(der)[1]); signed=children(tlv(top[1][1])[1]); content=children(signed[2][1])
    if content[0]!=(6,bytes.fromhex('2b060104018237020104')): raise ValueError('not Authenticode indirect data')
    indirect=children(tlv(content[1][1])[1]); digest=children(indirect[1][1]); oid=children(digest[0][1])[0]
    alg={bytes.fromhex('2b0e03021a'):'sha1',bytes.fromhex('608648016503040201'):'sha256'}.get(oid[1])
    if oid[0]!=6 or not alg or digest[1][0]!=4: raise ValueError('unsupported digest')
    return alg,digest[1][1].hex()

def signature(pe):
    c,n=pe.directory(4); length,rev,kind=struct.unpack_from('<IHH',pe.d,c)
    if not 8<=length<=n or kind!=2: raise ValueError('unsupported certificate')
    der=pe.d[c+8:c+length]; alg,expected=signed_digest(der); actual=authenticode_digest(pe,alg)
    try:
        run=subprocess.run(['openssl','smime','-verify','-inform','DER','-noverify'],input=der,capture_output=True,timeout=15)
        sig=run.returncode==0
    except (FileNotFoundError,subprocess.TimeoutExpired): sig=None
    return {'digest_algorithm':alg,'expected':expected,'computed':actual,'digest_pass':expected==actual,'pkcs7_signature_pass':sig,'chain_verified':False,'timestamp_verified':False}

def extractor(pe,name):
    d=pe.d; rdata=next(s for s in pe.sections if s['name']=='.rdata'); text=next(s for s in pe.sections if s['name']=='.text')
    lo=rdata['offset']; hi=lo+rdata['raw_size']; tlo=pe.base+text['rva']; thi=tlo+text['virtual_size']
    def va(p):return pe.base+rdata['rva']+p-lo
    def refs(v):return [lo+m.start() for m in re.finditer(re.escape(struct.pack('<I',v)),d[lo:hi]) if m.start()%4==0]
    needle=f'N4fwup{len(name)}{name}E'.encode()+b'\0'; p=d.find(needle,lo,hi)
    if p<0:return None
    found=[]
    for r in refs(va(p)):
        if r<lo+4:continue
        for v in refs(va(r-4)):
            if v<lo+4 or v+16>hi or pe.u32(v-4)!=0:continue
            methods=[]
            for k in range(v+4,min(v+4+64,hi-3),4):
                ptr=pe.u32(k)
                if not tlo<=ptr<thi:break
                methods.append(ptr)
            if len(methods)>=3:
                found.append({'typeinfo_va':hex(va(r-4)),'vtable_va':hex(va(v-4)),'method_vas':[hex(x) for x in methods]})
    return {'class':name,'candidates':found}

def inspect(path):
    d=path.read_bytes();pe=PE(d); out={'file':path.name,'sha256':sha(d),'resources':resources(pe),'authenticode':signature(pe)}
    out['extractors']=[r for n in ('TormentorFirmwareImageExtractor','Platypus2FirmwareImageExtractor') if (r:=extractor(pe,n)) is not None]
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('files',nargs='+',type=Path);p.add_argument('-o',type=Path);a=p.parse_args(); reports=[inspect(f) for f in a.files]; out=json.dumps(reports,indent=2)+'\n'
    if a.o:a.o.write_text(out,encoding='utf-8')
    else:print(out,end='')
    raise SystemExit(int(any(not r['authenticode']['digest_pass'] or r['authenticode']['pkcs7_signature_pass'] is False for r in reports)))
