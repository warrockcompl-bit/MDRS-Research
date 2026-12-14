"""Read-only inventory of Nokta package and version-pinned managed diagnostic text."""
import argparse, json, re, struct, zipfile
from pathlib import Path
from collections import Counter
from analyze import sha
from nokta_audit import cabinet, extract_cab, UPDATER_SHA, cil_body
from nokta_identity import metadata
from updater_pe import PE

MARKERS = {
    'downgrade_warning':'about to be downgraded',
    'revision_mismatch':'revision of target device is not supported',
    'model_mismatch':'does not match the target device family',
    'port_duplicate':'Duplicate USB Port Name found',
    'transfer_failure':'Update failed while sending data',
    'partial_failure':'Some of the components failed',
    'driver_ftdi_failure':'FTDI driver installation software failed',
    'driver_silab_failure':'Silab driver installation software failed',
}

def candidate_records(data):
    """Screen for observed Nokta headers; not a search for arbitrary plaintext."""
    hits=[]; start=0
    while True:
        p=data.find(b'\x21\x92',start)
        if p<0: break
        start=p+2
        if p+32>len(data): continue
        _,n,crop,model,unit,rev,major,minor=struct.unpack_from('<HII5H',data,p)
        if 0<n<=len(data)-p-32 and model in range(1,16) and 1<=unit<=3 and major<=100 and minor<=100:
            hits.append({'offset':p,'payload_bytes':n,'model':model,'unit':unit,'revision':rev,'major':major,'minor':minor})
    return hits

def compressed_uint(data,p):
    if p>=len(data): raise ValueError('truncated integer')
    a=data[p]
    if a<0x80:return a,p+1
    if a<0xc0 and p+2<=len(data):return ((a&0x3f)<<8)|data[p+1],p+2
    if a<0xe0 and p+4<=len(data):return ((a&0x1f)<<24)|int.from_bytes(data[p+1:p+4],'big'),p+4
    raise ValueError('invalid compressed integer')

def user_strings(heap):
    if not heap or heap[0]!=0: raise ValueError('invalid #US heap')
    p=1; result={}
    while p<len(heap):
        if heap[p]==0:p+=1;continue
        idx=p;n,p=compressed_uint(heap,p)
        if n<1 or n%2!=1 or p+n>len(heap):raise ValueError('invalid user string length')
        result[idx]=heap[p:p+n-1].decode('utf-16le');p+=n
    return result

def user_heap(data,pe):
    clr=pe.off(pe.directory(14)[0]);root=pe.off(struct.unpack_from('<I',data,clr+8)[0])
    p=root+16+struct.unpack_from('<I',data,root+12)[0];count=struct.unpack_from('<H',data,p+2)[0];p+=4
    for _ in range(count):
        off,n=struct.unpack_from('<II',data,p);end=data.index(b'\0',p+8);name=data[p+8:end];p=(end+4)&~3
        if name==b'#US':
            if root+off+n>len(data):raise ValueError('invalid #US stream')
            return data[root+off:root+off+n]
    raise ValueError('missing #US stream')

def diagnostics(data):
    if sha(data)!=UPDATER_SHA:raise ValueError('unknown updater')
    pe=PE(data); strings=user_strings(user_heap(data,pe));_,methods=metadata(data,pe)
    bodies=[(name,cil_body(data,pe,rva)) for name,rva in methods if rva]
    result={}
    for label,needle in MARKERS.items():
        matches=[(i,s) for i,s in strings.items() if needle in s]
        if len(matches)!=1:raise ValueError('unexpected diagnostic matches: '+label)
        i,s=matches[0];pat=b'\x72'+(0x70000000|i).to_bytes(4,'little')
        refs=[{'method':name,'offset':m.start()} for name,b in bodies for m in re.finditer(re.escape(pat),b)]
        if not refs:raise ValueError('no diagnostic reference: '+label)
        result[label]={'heap_offset':i,'text_sha256':sha(s.encode('utf-16le')),'reference_candidates':refs}
    return {'user_string_count':len(strings),'method_bodies':len(bodies),'diagnostics':result,'scope':'Version-pinned ldstr opcode/token byte matches, not a complete instruction decoder. No runtime recovery or downgrade test.'}

def kind(b):
    if b.startswith(b'MZ'):return 'MZ executable or driver'
    if b.startswith(b'\x30\x82'):return 'DER-like'
    if b.startswith(b'\x00\x00\x01\x00'):return 'ICO-like'
    if b.startswith(b'\xd0\xcf\x11\xe0'):return 'OLE compound file'
    if b.startswith(b'\x21\x92'):return 'Nokta record'
    if b.lstrip(b'\xef\xbb\xbf').startswith(b'<?xml'):return 'XML'
    return 'other'

def item(name,b):return {'name':name,'bytes':len(b),'sha256':sha(b),'kind':kind(b),'header_candidates':candidate_records(b)}

def audit(path):
    with zipfile.ZipFile(path) as z:
        infos=z.infolist()
        if len(infos)>100 or any(i.file_size>32*1024*1024 for i in infos):raise ValueError('ZIP bounds')
        if len({i.filename for i in infos})!=len(infos):raise ValueError('duplicate ZIP path')
        outer=[item(i.filename,z.read(i)) for i in infos if not i.is_dir()]
        cab,_=cabinet(z.read('DetectorUpdateSetup.msi'))
    updater,entries=extract_cab(cab);members=[]
    for entry in entries:
        b,_=extract_cab(cab,entry['name']);members.append(item(entry['name'],b))
    return {'package_sha256':sha(path.read_bytes()),'outer':outer,'cab_members':members,'cab_kind_counts':dict(Counter(x['kind'] for x in members)),'diagnostic_audit':diagnostics(updater),'scope':'Known uncompressed header heuristic only; does not recursively unpack nested PE resources, encrypted or compressed data; absence is not proof of absence of every firmware representation.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('package',type=Path);p.add_argument('-o',type=Path);a=p.parse_args();s=json.dumps(audit(a.package),indent=2)+'\n'
    if a.o:a.o.write_text(s,encoding='utf-8')
    else:print(s,end='')
