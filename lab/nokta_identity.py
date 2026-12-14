"""Read-only, version-pinned CLR field-reference audit. No serial or device access."""
import argparse, json, struct, zipfile
from pathlib import Path
from analyze import sha
from nokta_audit import UPDATER_SHA, cabinet, extract_cab, cil_body
from updater_pe import PE

FIELDS = {'Header_CropSize':95,'Header_Encryption':101,'SI_DataBlockSize':82,'SI_Revision':81,'SI_BrandModel':79}
EVIDENCE = {'PendIDRequest':('6272df53e54eac614d2df68c9340bc1c029c5c41207ed944c47d5c94373c9921',211), 'Get_Header':('5da770b0b2b638c6b08d7d9e12fbbea628f65a4258231bf2654ee268ecfe7c72',197),'QueryPorts':('963f2546c48aa0a149ae45b50a61dbc516d92fb049ccbc0eaf2c0a03a17309ce',983),'MainForm_Load':('a780c651915f5149ca26b600ce5a7ef3d3bf368e5b8d5488bb9acefe2f78dbb7',96)}

def metadata(data, pe):
    # This layout is deliberately restricted to the observed exact assembly.
    clr=pe.off(pe.directory(14)[0]); root=pe.off(struct.unpack_from('<I',data,clr+8)[0]); p=root+16+struct.unpack_from('<I',data,root+12)[0]
    count=struct.unpack_from('<H',data,p+2)[0]; p+=4; streams={}
    for _ in range(count):
        off,n=struct.unpack_from('<II',data,p); end=data.index(b'\0',p+8); streams[data[p+8:end].decode()]=(root+off,n); p=(end+4)&~3
    t=streams['#~'][0]; flags=data[t+6]; valid=struct.unpack_from('<Q',data,t+8)[0]; p=t+24; rows={}
    for i in range(64):
        if valid>>i&1: rows[i]=struct.unpack_from('<I',data,p)[0]; p+=4
    if flags&7 or any(n>=16384 for n in rows.values()): raise ValueError('unexpected metadata widths')
    sizes={0:10,1:6,2:14,3:2,4:6,5:2,6:14}
    strings,ns=streams['#Strings']
    def string(i):
        if i>=ns: raise ValueError('string index')
        return data[strings+i:data.index(b'\0',strings+i,strings+ns)].decode()
    fields={}; methods=[]
    for i in range(7):
        for j in range(rows.get(i,0)):
            at=p+j*sizes[i]
            if i==4: fields[j+1]=string(struct.unpack_from('<H',data,at+2)[0])
            if i==6:
                rva=struct.unpack_from('<I',data,at)[0]; name=string(struct.unpack_from('<H',data,at+8)[0]); methods.append((name,rva))
        p+=rows.get(i,0)*sizes[i]
    return fields,methods

def candidates(body, field):
    token=(0x04000000|field).to_bytes(4,'little')
    # Scan direct field opcode/token encodings only. Not a full instruction decoder.
    ops={0x7b:'read',0x7c:'address',0x7d:'write',0x7e:'read',0x7f:'address',0x80:'write'}
    return [{'offset':i,'operation':ops[body[i]]} for i in range(len(body)-4) if body[i] in ops and body[i+1:i+5]==token]

def audit(data):
    if sha(data)!=UPDATER_SHA: raise ValueError('unknown updater')
    pe=PE(data); fields,methods=metadata(data,pe)
    if len(methods)!=181 or len(fields)!=106 or any(fields.get(v)!=k for k,v in FIELDS.items()): raise ValueError('metadata mismatch')
    matches={k:[] for k in FIELDS}; checked={}; scanned=0
    for name,rva in methods:
        if not rva: continue
        body=cil_body(data,pe,rva); scanned+=1
        if name in EVIDENCE:
            digest,n=EVIDENCE[name]
            if len(body)!=n or sha(body)!=digest: raise ValueError('method evidence mismatch')
            checked[name]={'rva':hex(rva),'bytes':n,'sha256':digest}
        for field,idx in FIELDS.items():
            for hit in candidates(body,idx): matches[field].append({'method':name,**hit})
    if set(checked)!=set(EVIDENCE): raise ValueError('missing evidence')
    return {'updater_sha256':sha(data),'method_count':len(methods),'method_bodies_scanned':scanned,'field_count':len(fields),'methods':checked,'direct_field_encoding_candidates':matches,'counts':{k:{op:sum(x['operation']==op for x in hits) for op in ('read','write','address')} for k,hits in matches.items()},'scope':'Version-pinned opcode/token search, with selected method fingerprints reviewed manually. Not a full decoder; reflection, native code and device-side behavior are not assessed.'}

def load(package):
    with zipfile.ZipFile(package) as z:
        info=z.getinfo('DetectorUpdateSetup.msi')
        if info.file_size>32*1024*1024: raise ValueError('MSI too large')
        cab,_=cabinet(z.read(info))
    data,_=extract_cab(cab); return data

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('package',type=Path);p.add_argument('-o',type=Path);a=p.parse_args(); s=json.dumps(audit(load(a.package)),indent=2)+'\n'
    if a.o:a.o.write_text(s,encoding='utf-8')
    else:print(s,end='')
