#!/usr/bin/env python3
"""Read-only evidence audit of the exact Nokta V7.01 updater. No device access."""
import argparse
import ctypes as C
import ctypes.util
import json
import struct
import zipfile
from pathlib import Path
from analyze import inspect, sha
from updater_pe import PE

UPDATER_SHA = '8a02fa59727cd9390296ff80ecd0d4a67d894aa3a24dc14786cb96f886de818b'
MEMBER = '_C0D0465A5BC976FBEC1D49FD1B95ED17'
METHODS = {
    'CheckConfiguration': (0x9eec4, 1013, '752d29515c8893d8a04c78b47ca44728f341705920a18c966af274ad59b765aa'),
    'Check_Headers': (0x9ff94, 115, 'aa16c02b8e1961a97add42940cb153d338c4ee0cfc6f10628e9a2f187be8236c'),
    'ButtonProceed_Click': (0xa0114, 1065, '7703377c75cd59efd547054b555af867448fded5b096b7a3dc4b3f221eb0b20d'),
    'SendData': (0x9fe24, 127, '962566ded10c05466e43f76b77b50c4d18d99640494878d371fc01074cddb15a'),
}

def cabinet(msi):
    """Find the single contiguous CAB in this observed MSI, not a generic MSI parser."""
    p=msi.find(b'MSCF')
    if p < 0 or p+36>len(msi) or msi.find(b'MSCF',p+4)>=0:
        raise ValueError('expected one cabinet marker')
    n=struct.unpack_from('<I',msi,p+8)[0]
    if n<36 or p+n>len(msi): raise ValueError('invalid cabinet length')
    return msi[p:p+n],p

def extract_cab(cab, member=MEMBER):
    """Use libarchive in memory; never extract paths or execute files."""
    path=ctypes.util.find_library('archive')
    if not path: raise RuntimeError('libarchive unavailable; supply extracted --updater')
    lib=C.CDLL(path)
    specs={'archive_read_new':([],C.c_void_p), 'archive_read_support_format_cab':([C.c_void_p],C.c_int), 'archive_read_open_memory':([C.c_void_p,C.c_void_p,C.c_size_t],C.c_int), 'archive_read_next_header':([C.c_void_p,C.POINTER(C.c_void_p)],C.c_int), 'archive_entry_pathname':([C.c_void_p],C.c_char_p), 'archive_entry_size':([C.c_void_p],C.c_int64), 'archive_read_data':([C.c_void_p,C.c_void_p,C.c_size_t],C.c_ssize_t), 'archive_read_free':([C.c_void_p],C.c_int)}
    for name,(args,ret) in specs.items():
        f=getattr(lib,name);f.argtypes=args;f.restype=ret
    handle=lib.archive_read_new()
    if not handle: raise RuntimeError('archive allocation failed')
    buf=C.create_string_buffer(cab); entry=C.c_void_p();result=None;items=[]
    try:
        if lib.archive_read_support_format_cab(handle)!=0 or lib.archive_read_open_memory(handle,buf,len(cab))!=0: raise ValueError('cannot open CAB')
        while True:
            rc=lib.archive_read_next_header(handle,C.byref(entry))
            if rc==1:break
            if rc!=0:raise ValueError('CAB header error')
            name=lib.archive_entry_pathname(entry).decode('utf-8');n=lib.archive_entry_size(entry)
            if n<0 or n>32*1024*1024 or len(items)>=256:raise ValueError('CAB limits exceeded')
            data=C.create_string_buffer(n);pos=0
            while pos<n:
                got=lib.archive_read_data(handle,C.byref(data,pos),n-pos)
                if got<=0:raise ValueError('short CAB entry')
                pos+=got
            items.append({'name':name,'size':n,'sha256':sha(data.raw)})
            if name==member:
                if result is not None:raise ValueError('duplicate selected member')
                result=data.raw
        if result is None:raise ValueError('selected member not found')
        return result,items
    finally: lib.archive_read_free(handle)

def cil_body(data,pe,rva):
    p=pe.off(rva);tag=data[p]&3
    if tag==2: start=p+1;n=data[p]>>2
    elif tag==3:
        flags=struct.unpack_from('<H',data,p)[0];start=p+(flags>>12)*4;n=struct.unpack_from('<I',data,p+4)[0]
        if start<p+12:raise ValueError('invalid fat CIL header')
    else:raise ValueError('invalid CIL header')
    if start+n>len(data):raise ValueError('truncated CIL body')
    return data[start:start+n]

def audit_updater(data):
    if sha(data)!=UPDATER_SHA:raise ValueError('unknown updater; evidence addresses are version-specific')
    pe=PE(data);methods={}
    for name,(rva,size,expected) in METHODS.items():
        body=cil_body(data,pe,rva)
        if len(body)!=size or sha(body)!=expected:raise ValueError('method evidence mismatch: '+name)
        methods[name]={'rva':hex(rva),'bytes':size,'sha256':expected}
    return {'sha256':sha(data),'bytes':len(data),'methods':methods,'evidence_offsets':{'model_range_and_matching':[0x147,0x199],'second_pass_model_matching':[0x31f,0x367],'model_mismatch_branch':[0x1a9,0x1d4],'header_record_iteration':[0x15,0x73],'device_block_size':[0x1ad,0x1e4],'direct_FileContent_write':[0x39,0x5a]},'scope':'Exact CIL body fingerprints reproduce the reviewed code; this is not a generic decompiler or dynamic compatibility test.'}

def audit(package,updater=None):
    report={'package':inspect(package)}
    if updater is None:
        with zipfile.ZipFile(package) as z:
            info=z.getinfo('DetectorUpdateSetup.msi')
            if info.file_size>32*1024*1024:raise ValueError('MSI too large')
            msi=z.read(info)
        cab,offset=cabinet(msi);data,entries=extract_cab(cab)
        report['cabinet']={'msi_sha256':sha(msi),'offset':offset,'bytes':len(cab),'entries':entries}
    else:data=updater.read_bytes()
    report['updater']=audit_updater(data)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('package',type=Path);p.add_argument('--updater',type=Path);p.add_argument('-o',type=Path);a=p.parse_args();s=json.dumps(audit(a.package,a.updater),indent=2)+'\n'
    if a.o:a.o.write_text(s,encoding='utf-8')
    else:print(s,end='')
