#!/usr/bin/env python3
"""Offline exact-device USB descriptor audit; no raw traffic or string descriptors exported."""
import argparse
import bisect
import hashlib
import json
from pathlib import Path
from xterra_update_capture import records, descriptor_rows


def parse_configuration(data):
    if len(data) < 9 or data[:2] != b'\x09\x02' or int.from_bytes(data[2:4], 'little') != len(data):
        raise ValueError('Not a complete configuration descriptor')
    result = {'configuration_value': data[5], 'interface_count': data[4], 'interfaces': []}
    i = 9
    cur = None
    keys = set()
    while i < len(data):
        if i+2 > len(data) or data[i] < 2 or i+data[i] > len(data):
            raise ValueError('Truncated subdescriptor')
        chunk = data[i:i+data[i]]
        i += len(chunk)
        kind = chunk[1]
        if kind == 4:
            if len(chunk) != 9 or (chunk[2],chunk[3]) in keys:
                raise ValueError('Invalid or duplicate interface descriptor')
            keys.add((chunk[2],chunk[3]))
            cur = {'number':chunk[2], 'alternate':chunk[3], 'declared_endpoints':chunk[4],
                   'class':chunk[5], 'subclass':chunk[6], 'protocol':chunk[7], 'endpoints':[], 'hid_report_length':None}
            result['interfaces'].append(cur)
        elif kind == 5:
            if cur is None or len(chunk) < 7 or any(e['address']==chunk[2] for e in cur['endpoints']):
                raise ValueError('Invalid endpoint descriptor')
            cur['endpoints'].append({'address':chunk[2], 'transfer_type':chunk[3]&3,
                                    'max_packet_bytes':int.from_bytes(chunk[4:6],'little')&0x7ff,
                                    'interval':chunk[6]})
        elif kind == 0x21 and cur is not None and cur['class']==3:
            if len(chunk)<6 or len(chunk)!=6+3*chunk[5] or cur['hid_report_length'] is not None:
                raise ValueError('Invalid HID descriptor')
            sizes=[int.from_bytes(chunk[j+1:j+3],'little') for j in range(6,len(chunk),3) if chunk[j]==0x22]
            if len(sizes)!=1:
                raise ValueError('Expected one HID report descriptor')
            cur['hid_report_length']=sizes[0]
    if len({a['number'] for a in result['interfaces']})!=result['interface_count'] or any(len(a['endpoints'])!=a['declared_endpoints'] for a in result['interfaces']):
        raise ValueError('Descriptor interface or endpoint count mismatch')
    if any((n,0) not in keys for n,_ in keys):
        raise ValueError('Missing default alternate')
    return result


def parse_hid(data):
    # HID 1.11 short items; reject unsupported long items rather than guessing.
    pos=depth=0
    global_state={'size':0,'count':0,'id':0,'usage_page':0}
    stack=[]
    bits={}
    usage_pages=set()
    while pos<len(data):
        h=data[pos]; pos+=1
        if h==0xfe:
            raise ValueError('Unsupported HID long item')
        size=(0,1,2,4)[h&3]
        if pos+size>len(data):
            raise ValueError('Truncated HID item')
        value=int.from_bytes(data[pos:pos+size],'little'); pos+=size
        typ,tag=(h>>2)&3,h>>4
        if typ==1:
            field={0:'usage_page',7:'size',8:'id',9:'count'}.get(tag)
            if field:
                if tag==8 and not 1<=value<=255:
                    raise ValueError('Invalid report ID')
                global_state[field]=value
            elif tag==10:
                stack.append(global_state.copy())
            elif tag==11:
                if not stack: raise ValueError('Unmatched global pop')
                global_state=stack.pop()
        elif typ==0:
            if tag==10:
                depth+=1
                usage_pages.add(global_state['usage_page'])
            elif tag==12:
                depth-=1
                if depth<0: raise ValueError('Unmatched end collection')
            elif tag in (8,9,11):
                n=global_state['size']*global_state['count']
                if not depth or n<=0 or n>65536: raise ValueError('Invalid report field')
                key=({8:'input',9:'output',11:'feature'}[tag], global_state['id'])
                bits[key]=bits.get(key,0)+n
    if depth or stack or not bits:
        raise ValueError('Incomplete HID report descriptor')
    if any(rid==0 for _,rid in bits) and any(rid!=0 for _,rid in bits):
        raise ValueError('Mixed numbered and unnumbered reports')
    return {'collection_usage_pages':sorted(usage_pages), 'reports':[
        {'kind':kind,'report_id':rid,'payload_bits':n,'wire_bytes':(n+7)//8+bool(rid)} for (kind,rid),n in sorted(bits.items())],
        'feature_report_declared':any(kind=='feature' for kind,_ in bits)}


def audit(raw):
    phases=[(i,k,p) for i,k,v,p in descriptor_rows(records(raw)) if v==0x1c6e]
    if len(phases)!=3 or [p for _,_,p in phases]!=[0x1320,0x1321,0x1320] or len({k for _,k,_ in phases})!=1:
        raise ValueError('Expected exact three-phase detector sequence')
    key=phases[0][1]
    if any(k==key and v!=0x1c6e for _,k,v,_ in descriptor_rows(records(raw))):
        raise ValueError('Foreign device identity on reused address')
    starts=[i for i,_,_ in phases]
    pending={}
    configs=[[] for _ in phases]; hids=[[] for _ in phases]; config_counts=[None]*len(phases)
    for i,k,ep,transfer,info,status,irp,extra,data in records(raw):
        if k!=key or transfer!=2 or ep!=128 or len(extra)!=1: continue
        pair=(k,irp)
        if info==0 and extra==b'\0':
            pending.pop(pair,None)
            if not status and len(data)==8 and data[1]==6 and data[0] in (0x80,0x81) and data[3] in (1,2,0x22):
                pending[pair]=(i,data[0],data[3],data[2],int.from_bytes(data[4:6],'little'),int.from_bytes(data[6:8],'little'))
        elif info==1 and extra==b'\3':
            req=pending.pop(pair,None)
            if not req or status: continue
            at,request,kind,index,interface,length=req
            phase=bisect.bisect_right(starts,i)-1
            if phase<0 or len(data)>length: continue
            if kind==1 and request==0x80 and index==0 and interface==0 and i==starts[phase] and len(data)==18:
                config_counts[phase]=data[17]
            elif at>=starts[phase] and kind==2 and request==0x80 and interface==0 and len(data)>=9:
                if len(data)==int.from_bytes(data[2:4],'little'):
                    configs[phase].append((index,data))
            elif at>=starts[phase] and kind==0x22 and request==0x81 and index==0:
                hids[phase].append((interface,data))
    output=[]
    for j,(_,_,pid) in enumerate(phases):
        if config_counts[j]!=1 or len(set(configs[j]))!=1 or configs[j][0][0]!=0:
            raise ValueError('Incomplete or ambiguous configuration evidence')
        cfg=configs[j][0][1]; parsed=parse_configuration(cfg)
        unique=set(hids[j])
        report=[]
        for iface,blob in sorted(unique):
            matches=[x for x in parsed['interfaces'] if x['number']==iface and x['alternate']==0 and x['class']==3]
            if len(matches)!=1 or len(blob)!=matches[0]['hid_report_length'] or sum(i==iface for i,_ in unique)!=1:
                raise ValueError('Unmatched or conflicting HID report descriptor')
            report.append({'interface':iface,'sha256':hashlib.sha256(blob).hexdigest(),**parse_hid(blob)})
        output.append({'phase':('initial_pc','update','final_pc')[j], 'pid':f'{pid:04x}',
                       'device_configuration_count':config_counts[j], 'configuration_sha256':hashlib.sha256(cfg).hexdigest(),
                       **parsed, 'hid_report_descriptors':report, 'report_descriptor_observed':bool(report)})
    return {'capture_sha256':hashlib.sha256(raw).hexdigest(),'phases':output}


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('captures',nargs=2,type=Path); p.add_argument('-o','--output',required=True,type=Path)
    a=p.parse_args(); r={'schema':1,'captures':[audit(x.read_bytes()) for x in a.captures]}
    with a.output.open('x',encoding='utf-8') as f: json.dump(r,f,indent=2);f.write('\n')


if __name__=='__main__': main()
