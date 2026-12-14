#!/usr/bin/env python3
"""Offline aggregate chronology for two pinned X-Terra Pro update captures.
No device access, packet replay, payload export or bootloader decoding.
Strictly scoped to the observed single-interface USBPcap file format.
"""
import argparse
import binascii
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import struct

EXPECTED = {
    '8d53a8e4a5ccf4cf08afdba3fdebac2917df67137932c0f4d99815ddcea51e70': {
        'name':'downgrade','size':10957004,'packets':128904,
        'frames':[[2363,2639],[794,781],[29,70]],
        'reports':[[31435,2634],[13098,781],[29,70]],
        'extended':[[1817,0],[769,0],[0,0]],'repeats':[615,0,0],
        'control':'073e755b817ce32e0e4e336820c6387e322a1f6d41d02a223ea89a25478fb14e'},
    '6d8deb2aaa2bbc1392349058a246f9f6de8298bcf283df5dc2cbbfd1a096c3a0': {
        'name':'upgrade','size':9725272,'packets':107194,
        'frames':[[2643,2923],[794,781],[28,56]],
        'reports':[[34083,2919],[13098,781],[28,56]],
        'extended':[[1965,0],[769,0],[0,0]],'repeats':[442,321,0],
        'control':'ff2814d0d145021706b169f9130c2104831775dbcbfc5b0d8a6425edde5f0015'},
}
FILES = {0x2b49:('CPUAPP',967696,946,'041511bca00c7839b98d85eb603518a18d7b1b5f74848a33217bf8fdcb231765'),
         0x2b4a:('CPUNET',263184,258,'167e109da02e749315b45590e9696ad06a64a6ae1fa1eea6ec3c54d6a78b9835'),
         0x2af8:('Control Pod',787456,769,None)}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def records(raw):
    pos = count = 0
    section = interface = False
    while pos < len(raw):
        require(pos+12 <= len(raw), 'short block')
        kind, size = struct.unpack_from('<II',raw,pos)
        require(size>=12 and size%4==0 and pos+size<=len(raw), 'invalid block size')
        require(struct.unpack_from('<I',raw,pos+size-4)[0]==size, 'block footer')
        b=raw[pos+8:pos+size-4]; pos+=size
        if kind==0x0a0d0d0a:
            require(not section and len(b)>=16 and b[:4]==b'\x4d\x3c\x2b\x1a','section')
            section=True
        elif kind==1:
            require(section and not interface and len(b)>=8 and struct.unpack_from('<H',b)[0]==249,'USBPcap interface')
            interface=True
        elif kind==6:
            require(interface and len(b)>=20,'packet block')
            idx,_,_,cap,original=struct.unpack_from('<IIIII',b)
            require(idx==0 and cap==original and 27<=cap<=len(b)-20,'packet capture length')
            pkt=b[20:20+cap]
            h,irp,status,_,info,bus,dev,ep,transfer,n=struct.unpack_from('<HQIHBHHBBI',pkt)
            require(27<=h<=cap and h+n==cap and info in (0,1),'USBPcap header')
            count+=1
            yield count,(bus,dev),ep,transfer,info,status,irp,pkt[27:h],pkt[h:]
        else:
            raise ValueError('unsupported block')


def descriptors(raw):
    pending={}; rows=[]
    for i,k,ep,transfer,info,status,irp,extra,data in records(raw):
        if transfer!=2 or ep!=128 or status or len(extra)!=1: continue
        if info==0 and extra==b'\0' and len(data)==8 and data[:4]==b'\x80\x06\0\x01':
            pending[k,irp]=i
        elif info==1 and extra==b'\3' and pending.pop((k,irp),None) is not None:
            if len(data)==18 and data[:2]==b'\x12\x01':
                rows.append((i,k,*struct.unpack_from('<HH',data,8)))
    return rows


def cobs(encoded):
    pos=0; raw=bytearray()
    while pos<len(encoded):
        n=encoded[pos];pos+=1
        require(n>0 and pos+n-1<=len(encoded),'invalid COBS')
        raw.extend(encoded[pos:pos+n-1]);pos+=n-1
        if n!=255 and pos<len(encoded): raw.append(0)
    return bytes(raw)


def decode(encoded):
    raw=cobs(encoded)
    require(len(raw)>=4,'short message')
    n,width=raw[0],1
    if n&128:
        require(len(raw)>=5 and not raw[1]&128,'extended length')
        n,width=(n&127)*128+raw[1],2
        require(n>=128,'noncanonical extended length')
    require(len(raw)==n+width+3,'message length')
    require(binascii.crc_hqx(raw[:-2],0x1d0f)==int.from_bytes(raw[-2:],'big'),'CRC')
    return raw[width:-2],width


def parse_event(phase,ep,msg):
    """Only file-put/response and short exchange shapes. No other payload retained."""
    if phase not in (0,1):return None
    if phase==0:
        prefix=b'\xf4\x11' if ep==1 else b'\xf4\x21'
        if not msg.startswith(prefix): return None
        msg=msg[2:]
    if ep==1 and msg.startswith(b'\xff\x42\0\x4e'):
        require(len(msg)>=12,'put header')
        fid,offset,n=struct.unpack_from('>HIH',msg,4)
        require(fid in FILES and (fid==0x2af8)==(phase==1),'put identity')
        require(len(msg)==12+n and n in (0,16,1024),'put length')
        return ('put',fid,offset,n,msg[12:])
    if ep==129 and msg.startswith(b'\xff\x82\0\x4e'):
        require(len(msg)==12,'response length')
        fid,offset,n=struct.unpack_from('>HIH',msg,4)
        require(fid in FILES and (fid==0x2af8)==(phase==1) and n==0,'response identity')
        return ('ack',fid,offset,n,None)
    # Separate short exchange shapes, no payload interpretation.
    if ep==1 and msg.startswith(b'\xff\x02\0\x4e'):
        require(len(msg)==6,'short request length')
        return ('query',None,None,None,None)
    if ep==129 and msg.startswith(b'\xff\xc2\0\x4e'):
        require(len(msg)==18,'short response length')
        return ('reply',None,None,None,None)
    return None


def summarize(events, queries=(), replies=()):
    """Strictly preceding observations, not causal pairing or retry diagnosis."""
    # Input events are tuples (ordinal, kind, offset, length).
    seen={}; last_ack={}; pending=defaultdict(list)
    repeats=Counter(); ack_candidates=Counter(); repeat_following_ack=Counter()
    gaps=[]; terminal=[]; last_nonempty=None; last_put=None
    duplicate_offsets=Counter(); repeat_runs=[]; active=0; previous_was_duplicate=False
    intervening=Counter(); first_ordinal_by_offset={}; last_ordinal_by_offset={}
    for ordinal,kind,offset,n in events:
        if kind=='put':
            if n==0:
                terminal.append({'put_ordinal':ordinal,'offset':offset})
                last_put=(ordinal,offset,n)
                continue
            end=offset+n; previous=seen.get(offset)
            if previous is not None:
                duplicate_offsets[offset]+=1
                prior_ack=last_ack.get(end,-1)
                category=('same_end_response_after_previous_put' if prior_ack>previous else 'same_end_response_only_before_previous_put' if prior_ack>=0 else 'no_preceding_same_end_response')
                repeats[category]+=1
                if last_put is not None and last_put[1]==offset:
                    repeat_following_ack['same_offset_as_last_put']+=1
                else:
                    repeat_following_ack['different_offset_from_last_put']+=1
                nq=bisect_left(queries,ordinal)-bisect_right(queries,previous)
                nr=bisect_left(replies,ordinal)-bisect_right(replies,previous)
                intervening[f'{category}:query={nq}:reply={nr}']+=1
                active+=1;previous_was_duplicate=True
            else:
                if previous_was_duplicate:repeat_runs.append(active);active=0
                previous_was_duplicate=False
            first_ordinal_by_offset.setdefault(offset,ordinal)
            last_ordinal_by_offset[offset]=ordinal
            seen[offset]=ordinal
            pending[end].append(ordinal)
            if last_nonempty is not None:
                po,pn=last_nonempty
                gaps.append('contiguous' if offset==po+pn else 'same_offset' if offset==po else 'backward' if offset<po else 'forward_gap')
            last_nonempty=(offset,n)
            last_put=(ordinal,offset,n)
        elif kind=='ack':
            # Count possible preceding same-end puts since previous response.
            candidates=pending.pop(offset,[])
            if last_put is not None and last_put[2]==0 and terminal and 'following_response_ordinal' not in terminal[-1]:
                terminal[-1].update(following_response_ordinal=ordinal,following_response_offset=offset)
                ack_candidates['first_response_after_terminal_put']+=1
            elif offset==0:
                ack_candidates['other_zero_offset']+=1
            else:
                ack_candidates['one_since_previous_same_end_response' if len(candidates)==1 else 'multiple_since_previous_same_end_response' if candidates else 'none_since_previous_same_end_response']+=1
            last_ack[offset]=ordinal
    if active:repeat_runs.append(active)
    # Count distinct repeat-offset intervals containing at least one short exchange.
    query_runs=sum(bisect_left(queries,last_ordinal_by_offset[o])>bisect_right(queries,first_ordinal_by_offset[o]) for o in duplicate_offsets)
    reply_runs=sum(bisect_left(replies,last_ordinal_by_offset[o])>bisect_right(replies,first_ordinal_by_offset[o]) for o in duplicate_offsets)
    return {'repeat_categories':dict(sorted(repeats.items())),
            'intervening_short_exchange_shapes':dict(sorted(intervening.items())),
            'repeat_offset_runs_with_query':query_runs,
            'repeat_offset_runs_with_reply':reply_runs,
            'repeat_previous_put_relation':dict(sorted(repeat_following_ack.items())),
            'response_candidate_counts':dict(sorted(ack_candidates.items())),
            'offset_transitions':dict(sorted(Counter(gaps).items())),
            'duplicate_distinct_offsets':len(duplicate_offsets),
            'max_repeats_per_offset':max(duplicate_offsets.values(),default=0),
            'duplicate_runs':len(repeat_runs),'max_duplicate_run':max(repeat_runs,default=0),
            'unanswered_since_last_same_end_response':sum(map(len,pending.values())),
            'terminal':terminal,
            'last_six_component_events':[dict(relative_ordinal=o,kind=k,offset=a,length=n) for o,k,a,n in events[-6:]]}


def independent_checks(events, summary, queries, replies):
    groups=defaultdict(list); response_groups=defaultdict(list)
    puts=[(o,a,n) for o,k,a,n in events if k=='put' and n]
    for o,k,a,n in events:
        if k=='put' and n:groups[(a,n)].append(o)
        elif k=='ack':response_groups[a].append(o)
    labels=Counter(); exchanges=Counter(); prior_pairs=0
    for (a,n),ordinals in groups.items():
        responses=response_groups[a+n]
        for previous,current in zip(ordinals,ordinals[1:]):
            previous_responses=[r for r in responses if r<current]
            between=any(previous<r<current for r in responses)
            category=('same_end_response_after_previous_put' if between else 'same_end_response_only_before_previous_put' if previous_responses else 'no_preceding_same_end_response')
            labels[category]+=1;prior_pairs+=1
            nq=sum(previous<r<current for r in queries);nr=sum(previous<r<current for r in replies)
            exchanges[f'{category}:query={nq}:reply={nr}']+=1
    require(dict(labels)==summary['repeat_categories'],'independent repeat categories')
    require(dict(exchanges)==summary['intervening_short_exchange_shapes'],'independent short exchange intervals')
    require(sum(len(x)>1 for x in groups.values())==summary['duplicate_distinct_offsets'],'independent repeated offsets')
    require(max((len(x)-1 for x in groups.values()),default=0)==summary['max_repeats_per_offset'],'independent max repeats')
    offsets=[a for _,a,_ in puts]
    require(offsets==sorted(offsets),'independent monotonic offsets')
    require(sum(a==b for a,b in zip(offsets,offsets[1:]))==prior_pairs,'independent adjacent repeats')
    # For each response other than the first after the terminal put, count the
    # same-end nonempty puts since the previous response at that end.
    candidates=Counter();term=summary['terminal'][0]['following_response_ordinal']
    for end,rs in response_groups.items():
        ps=[o for o,a,n in puts if a+n==end]
        for before,current in zip([-1]+rs,rs):
            if current==term:category='first_response_after_terminal_put'
            elif end==0:category='other_zero_offset'
            else:
                count=sum(before<o<current for o in ps)
                category=('one_since_previous_same_end_response' if count==1 else 'multiple_since_previous_same_end_response' if count>1 else 'none_since_previous_same_end_response')
            candidates[category]+=1
    require(dict(candidates)==summary['response_candidate_counts'],'independent response candidates')
    return {'structural_predicates':7,'repeat_intervals':prior_pairs,'response_intervals':sum(map(len,response_groups.values()))}


def audit(raw):
    digest=hashlib.sha256(raw).hexdigest(); require(digest in EXPECTED,'capture digest')
    ref=EXPECTED[digest];require(len(raw)==ref['size'],'capture size')
    desc=descriptors(raw); target=[(i,k,p) for i,k,v,p in desc if v==0x1c6e]
    require(len(target)==3 and [p for _,_,p in target]==[0x1320,0x1321,0x1320] and len({k for _,k,_ in target})==1,'descriptor phases')
    key=target[0][1];require(not any(k==key and v!=0x1c6e for _,k,v,_ in desc),'foreign identity')
    scopes={i:j for j,(i,_,_) in enumerate(target)};phase=None;buffers={1:bytearray(),129:bytearray()}
    frames=[[0,0] for _ in range(3)];reports=[[0,0] for _ in range(3)];extended=[[0,0] for _ in range(3)]
    chunks=defaultdict(dict);events=defaultdict(list);counts=Counter();short_ordinals=defaultdict(list);ordinal=0;packets=0
    for i,k,ep,transfer,info,status,_,extra,data in records(raw):
        packets=i
        if k!=key:continue
        if i in scopes:
            require(not any(buffers.values()),'partial at phase boundary');phase=scopes[i]
        if phase is None or transfer!=1 or not data:continue
        require(not status and not extra and ep in buffers and len(data)==64 and info==(ep>>7),'interrupt payload')
        direction=ep>>7;reports[phase][direction]+=1;buf=buffers[ep]
        for byte in data:
            if byte:
                buf.append(byte);require(len(buf)<=16512,'overlong message');continue
            if not buf:continue
            msg,w=decode(bytes(buf));buf.clear();frames[phase][direction]+=1;extended[phase][direction]+=int(w==2);ordinal+=1
            ev=parse_event(phase,ep,msg)
            if ev is None:continue
            kind,fid,offset,n,payload=ev;counts[phase,kind]+=1
            if kind in ('query','reply'):short_ordinals[phase,kind].append(ordinal)
            if fid is not None:
                events[fid].append((ordinal,kind,offset,n))
                if kind=='put' and n:
                    prev=chunks[fid].get(offset)
                    require(prev is None or prev==payload,'conflicting duplicate')
                    chunks[fid][offset]=payload
    require(not any(buffers.values()),'incomplete message')
    require(packets==ref['packets'] and frames==ref['frames'] and reports==ref['reports'] and extended==ref['extended'],'saved capture counters')
    require(set(events)==set(FILES)==set(chunks),'component set')
    components=[]
    require(max(e[0] for e in events[0x2b49])<min(e[0] for e in events[0x2b4a]),'radio component intervals overlap')
    for j,(fid,(name,size,unique,expected_hash)) in enumerate(FILES.items()):
        expected_hash=expected_hash or ref['control'];h=hashlib.sha256();pos=0
        for offset,payload in sorted(chunks[fid].items()):
            require(offset==pos,'component gap');h.update(payload);pos+=len(payload)
        require(pos==size and len(chunks[fid])==unique and h.hexdigest()==expected_hash,'component identity')
        es=events[fid];p=int(fid==0x2af8)
        summary=summarize(es,short_ordinals[p,'query'],short_ordinals[p,'reply']);puts=sum(k=='put' and n>0 for _,k,_,n in es);acks=sum(k=='ack' for _,k,_,_ in es)
        require(puts-unique==ref['repeats'][j] and sum(summary['repeat_categories'].values())==puts-unique,'duplicate count')
        require(len(summary['terminal'])==1 and summary['terminal'][0]['offset']==size,'terminal put')
        require({o+len(b) for o,b in chunks[fid].items()}<={o for _,k,o,_ in es if k=='ack'},'response offset coverage')
        require(summary['terminal'][0].get('following_response_offset') is not None,'missing response after terminal put')
        require(acks==puts+1,'saved put/response shape counts')
        require(summary['terminal'][0]['following_response_offset']==size if fid==0x2af8 else True,'Control Pod terminal offset')
        if fid==0x2af8:
            require(len(es)%2==0 and all(a[1]=='put' and b[1]=='ack' and a[0]<b[0] and a[2]+a[3]==b[2] for a,b in zip(es[::2],es[1::2])),'Control Pod filtered chronology')
        independent=independent_checks(es,summary,short_ordinals[p,'query'],short_ordinals[p,'reply'])
        components.append({'independent_checks':independent,'component':name,'body_bytes':size,'body_sha256':expected_hash,'unique_chunks':unique,'nonempty_puts':puts,'responses':acks,**summary})
    require(counts[0,'query']==counts[0,'reply']==(493 if ref['name']=='downgrade' else 611) and counts[1,'query']==counts[1,'reply']==0,'saved short exchange counts')
    return {'name':ref['name'],'capture_sha256':digest,'packets':packets,'logical_messages':sum(map(sum,frames)),'components':components,'short_exchange_counts':[{'phase':p,'requests':counts[p,'query'],'responses':counts[p,'reply']} for p in (0,1)]}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('captures',nargs=2,type=Path);args=parser.parse_args()
    r=[audit(p.read_bytes()) for p in args.captures]
    require({x['name'] for x in r}=={'downgrade','upgrade'},'expected distinct sessions')
    print(json.dumps({'schema':1,'sessions':sorted(r,key=lambda x:x['name'])},indent=2,sort_keys=True))

if __name__=='__main__':main()
