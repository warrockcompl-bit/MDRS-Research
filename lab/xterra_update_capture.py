#!/usr/bin/env python3
"""Offline USBPcap factory-update reconstruction; exports only aggregate evidence.
The input capture may contain unrelated USB devices; their payloads are not decoded
or copied to the report. No device I/O, replay, or firmware export.
"""
import argparse
import binascii
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import struct
from xterra_wire_review import decode_cobs, LIMIT

IDS = {'2af8': 'TMTRCP01', '2b49': 'TMTRGLA1', '2b4a': 'TMTRGLN1'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def decode_message(encoded):
    raw = decode_cobs(encoded)
    if len(raw) < 4:
        raise ValueError('Short logical message')
    n, width = raw[0], 1
    if n & 128:
        if len(raw) < 5 or raw[1] & 128:
            raise ValueError('Unsupported extended length')
        n, width = (n & 127) * 128 + raw[1], 2
        if n < 128:
            raise ValueError('Noncanonical length')
    if len(raw) != n + width + 3:
        raise ValueError('Logical frame length mismatch')
    if binascii.crc_hqx(raw[:-2], 0x1D0F) != int.from_bytes(raw[-2:], 'big'):
        raise ValueError('Logical frame CRC mismatch')
    return raw[width:-2], width


def records(raw, timestamps=None):
    if not raw or len(raw) > LIMIT:
        raise ValueError('Invalid capture size')
    pos = count = 0
    section = interface = False
    resolution = 6
    offset_seconds = 0
    while pos < len(raw):
        if pos + 12 > len(raw):
            raise ValueError('Short block')
        kind, size = struct.unpack_from('<II', raw, pos)
        if size < 12 or size % 4 or pos + size > len(raw) or struct.unpack_from('<I', raw, pos+size-4)[0] != size:
            raise ValueError('Invalid block')
        body = raw[pos+8:pos+size-4]
        pos += size
        if kind == 0x0A0D0D0A:
            if section or len(body) < 16 or body[:4] != b'\x4d\x3c\x2b\x1a':
                raise ValueError('Unsupported section')
            section = True
        elif kind == 1:
            if not section or interface or len(body) < 8 or struct.unpack_from('<H', body)[0] != 249:
                raise ValueError('Expected USBPcap interface')
            if timestamps is not None:
                # PCAPNG defaults to 10^-6 seconds; this mode accepts only
                # explicitly specified or default microsecond timestamps.
                cursor = 8
                seen = False
                offset_seen = False
                while cursor < len(body):
                    if cursor + 4 > len(body):
                        raise ValueError('Truncated interface option')
                    code, size_opt = struct.unpack_from('<HH', body, cursor)
                    cursor += 4
                    padded = (size_opt + 3) & ~3
                    if cursor + padded > len(body):
                        raise ValueError('Truncated interface option value')
                    if code == 0:
                        if size_opt or cursor != len(body):
                            raise ValueError('Malformed interface option terminator')
                        break
                    if code == 9:
                        if seen or size_opt != 1:
                            raise ValueError('Ambiguous timestamp resolution')
                        resolution = body[cursor]
                        seen = True
                    if code == 14:
                        if offset_seen or size_opt != 8:
                            raise ValueError('Malformed or duplicate timestamp offset')
                        offset_seconds = struct.unpack_from('<q', body, cursor)[0]
                        offset_seen = True
                    cursor += padded
                if resolution != 6:
                    raise ValueError('Expected microsecond capture timestamps')
            interface = True
        elif kind == 6:
            if not interface or len(body) < 20:
                raise ValueError('Missing interface')
            idx, hi, lo, cap, original = struct.unpack_from('<IIIII', body)
            if idx or cap != original or cap < 27 or cap + 20 > len(body):
                raise ValueError('Truncated or foreign packet')
            packet = body[20:20+cap]
            h, irp, status, _, info, bus, dev, ep, transfer, n = struct.unpack_from('<HQIHBHHBBI', packet)
            if not 27 <= h <= cap or h+n != cap or info not in (0,1):
                raise ValueError('Invalid USBPcap header')
            count += 1
            if timestamps is not None:
                timestamps[count] = ((hi << 32) | lo) + offset_seconds*1000000
            yield count, (bus,dev), ep, transfer, info, status, irp, packet[27:h], packet[h:]
        else:
            raise ValueError('Unsupported block')


def descriptor_rows(rows):
    pending = {}
    result = []
    for i, key, ep, transfer, info, status, irp, extra, data in rows:
        if transfer != 2 or ep != 128 or status or len(extra) != 1:
            continue
        if info == 0 and extra == b'\0' and data[:4] == b'\x80\x06\0\x01' and len(data)==8:
            pending[key,irp] = i
        elif info == 1 and extra == b'\x03' and pending.pop((key,irp),None) is not None:
            if len(data)==18 and data[:2] == b'\x12\x01':
                result.append((i,key,*struct.unpack_from('<HH',data,8)))
    return result


def reassemble(entries):
    chunks = {}
    repeated = empty = 0
    for offset, payload in entries:
        if not payload:
            empty += 1
            continue
        if offset in chunks:
            if chunks[offset] != payload:
                raise ValueError('Conflicting repeated chunk')
            repeated += 1
        chunks[offset] = payload
    result = bytearray()
    for offset, payload in sorted(chunks.items()):
        if offset != len(result):
            raise ValueError('Noncontiguous component')
        result.extend(payload)
    if not result:
        raise ValueError('Empty component')
    return bytes(result), len(chunks), repeated, empty


def review_control_events(events, phase_end):
    """Check chronological Control Pod transfers, not merely offset membership.

    Events contain only packet indices, classified frame metadata and selected
    non-private version fields. No session credentials or payload bytes retained.
    """
    chunks = [e for e in events if e['kind'] in ('put', 'ack')]
    offset = pairs = data_pairs = 0
    terminal = False
    gaps = []
    for i in range(0, len(chunks), 2):
        if i+1 == len(chunks):
            raise ValueError('Unpaired Control Pod transfer')
        a, b = chunks[i:i+2]
        if (a['kind'], b['kind']) != ('put', 'ack') or a['packet'] >= b['packet']:
            raise ValueError('Invalid chronological acknowledgment')
        if terminal or a['offset'] != offset or b['offset'] != offset + a['length'] or b['length'] != 0:
            raise ValueError('Invalid Control Pod offset or terminal ordering')
        if a['length']:
            offset += a['length']; data_pairs += 1
        else:
            terminal = True
        pairs += 1
        gaps.append(b['packet']-a['packet'])
    if not chunks or not terminal or not data_pairs:
        raise ValueError('Missing Control Pod data or terminal transfer')
    first, last = chunks[0]['packet'], chunks[-1]['packet']
    post = [e for e in events if e['packet'] > last]
    # The observed final outbound control frame is not an explicit success response.
    final = [e for e in post if e['kind'] == 'other' and e['direction'] == 'out' and e['shape'] == 'ff420005:4']
    return {'data_pairs':data_pairs,'terminal_pairs':pairs-data_pairs,
            'bytes':offset,'first_put_packet':first,'last_ack_packet':last,
            'first_ack_packet_gap':gaps[0], 'max_ack_packet_gap':max(gaps),
            'other_messages_between_first_put_and_last_ack':sum(e['kind']=='other' and first<=e['packet']<=last for e in events),
            'boot_version_fields':sorted({e['version'] for e in events if 'version' in e}),
            'pre_transfer_shape_counts':dict(sorted(Counter(e['direction']+':'+e['shape'] for e in events if e['kind']=='other' and e['packet']<first).items())),
            'post_transfer_shapes':[e['direction']+':'+e['shape'] for e in post],
            'final_control_request_observed':len(final)==1,
            'final_control_request_packet':final[0]['packet'] if len(final)==1 else None,
            'application_descriptor_packet':phase_end,
            'explicit_final_acceptance_response_established':False}


def control_timing_summary(events, timeline, timestamps):
    """Host-capture elapsed times, not MCU execution or flash-write timings."""
    from statistics import median
    import math
    chunks = [e for e in events if e['kind'] in ('put', 'ack')]
    def delta(a, b):
        value = timestamps[b] - timestamps[a]
        if value < 0:
            raise ValueError('Timestamp reversal at selected Control Pod anchors')
        return value
    # The chronological event validator has already checked pairing and offsets.
    gaps = [delta(a['packet'], b['packet']) for a,b in zip(chunks[::2],chunks[1::2])]
    for a,b in zip(chunks,chunks[1:]):
        delta(a['packet'],b['packet'])
    data = gaps[:-1]
    from itertools import pairwise
    def stats(values):
        ordered=sorted(values)
        return {'count':len(values),'min':ordered[0],'median':median(ordered),
                'p95_nearest_rank':ordered[math.ceil(.95*len(values))-1],'max':ordered[-1]}
    first,last=timeline['first_put_packet'],timeline['last_ack_packet']
    final=timeline['final_control_request_packet']
    app=timeline['application_descriptor_packet']
    return {'units':'microseconds','data_ack_elapsed':stats(data),
            'first_data_ack_elapsed':data[0],
            'terminal_ack_elapsed':gaps[-1],
            'first_put_completion_to_terminal_ack':delta(first,last),
            'terminal_ack_to_application_descriptor':delta(last,app),
            'terminal_ack_to_final_control_request':delta(last,final) if final is not None else None,
            'final_control_request_to_application_descriptor':delta(final,app) if final is not None else None,
            'capture_order_reversals':sum(b<a for a,b in pairwise(timestamps.values())),
            'absolute_timestamps_exported':False,
            'device_execution_time_established':False}


class PhaseIdentity:
    """Correlate only previously identified, non-private direct identity selectors."""
    FIELDS = {0x0003: ('version', 5), 0x0014: ('product_tuple', 6),
              0x0023: ('hardware', 1), 0x006e: ('model', 1)}

    def __init__(self):
        self.pending = set()
        self.values = defaultdict(Counter)

    def observe(self, ep, msg):
        if len(msg) < 4 or msg[0] != 0xff or msg[1] not in (2, 0x82):
            return
        selector = int.from_bytes(msg[2:4], 'big')
        if selector not in self.FIELDS:
            return
        name, width = self.FIELDS[selector]
        if ep == 1 and msg[1] == 2:
            if len(msg) != 4 or selector in self.pending:
                raise ValueError('Ambiguous identity request')
            self.pending.add(selector)
        elif ep == 129 and msg[1] == 0x82:
            if len(msg) != 4 + width or selector not in self.pending:
                raise ValueError('Unpaired or malformed identity response')
            self.pending.remove(selector)
            data = msg[4:]
            if name == 'version':
                value = '.'.join(map(str, data[:3])) + '+' + str(int.from_bytes(data[3:], 'big'))
            elif name == 'product_tuple':
                value = struct.unpack('>HHH', data)
            else:
                value = data[0]
            self.values[name][value] += 1
        else:
            raise ValueError('Identity response direction mismatch')

    def report(self):
        if self.pending:
            raise ValueError('Unanswered identity request')
        if any(len(values) != 1 for values in self.values.values()):
            raise ValueError('Conflicting identity in one descriptor phase')
        return {name: {'value': list(value) if isinstance(value, tuple) else value, 'pairs': count}
                for name, values in sorted(self.values.items())
                for value, count in values.items()}


class ComponentValidity:
    """Observed 006F status and file-transfer anchors; no authorization inference.

    Requests can overlap and responses can be unsolicited. Count ambiguous groups
    separately, never invent a FIFO assignment. Only known status fields and
    packet ordinals are exported, not unrelated message data.
    """
    def __init__(self):
        self.pending = defaultdict(list)
        self.overlap = set()
        self.observations = []
        self.counts = Counter()
        self.anchors = {}

    def observe(self, packet, ep, msg):
        if msg[:1] == b'\xff':
            route, body = 'direct', msg
        elif msg[:3] in (b'\xf4\x11\xff', b'\xf4\x21\xff'):
            if msg[1] != (0x11 if ep == 1 else 0x21):
                raise ValueError('Wrapped direction mismatch')
            route, body = 'wrapped', msg[2:]
        else:
            return
        if len(body) < 4:
            return
        if route == 'wrapped' and body[:4] in (b'\xff\x42\x00\x4e', b'\xff\x82\x00\x4e'):
            if len(body) < 12:
                raise ValueError('Short file transfer')
            fid = body[4:6].hex()
            if fid in ('2b49', '2b4a'):
                off, size = struct.unpack_from('>IH', body, 6)
                kind = 'put' if body[1] == 0x42 else 'ack'
                if (kind == 'put' and (ep != 1 or len(body) != 12 + size)) or (kind == 'ack' and (ep != 129 or len(body) != 12)):
                    raise ValueError('Invalid wrapped file transfer')
                if kind == 'ack' and size:
                    raise ValueError('Unexpected ACK size')
                name = 'terminal_put' if kind == 'put' and not size else kind
                entry = self.anchors.setdefault(fid, {})
                anchor = {'packet': packet, 'offset': off, 'length': size}
                entry.setdefault('first_' + name, anchor)
                entry['last_' + name] = anchor
        if body[2:4] != b'\x00\x6f':
            return
        typ, payload = body[1], body[4:]
        if ep == 1 and typ == 2 and not payload:
            self.counts[route + ':requests'] += 1
            if self.pending[route]:
                self.overlap.add(route)
            self.pending[route].append(packet)
        elif ep == 129 and typ == 0x82 and len(payload) == 9:
            if not self.pending[route]:
                relation = 'unpaired'
            elif route in self.overlap:
                relation = 'ambiguous_overlap'
                self.pending[route].pop()
                if not self.pending[route]:
                    self.overlap.remove(route)
            else:
                relation = 'single_pending_request'
                self.pending[route].pop()
            # Exact existing v0.169 decoder for nine-byte status shape.
            from xterra_status_review import component_status
            state = component_status(payload)
            self.counts[route + ':' + relation] += 1
            self.observations.append(dict(packet=packet, route=route, relation=relation, **state))
        else:
            self.counts[f'{route}:other:{ep:02x}:{typ:02x}:{len(payload)}'] += 1

    def report(self):
        return {'counts': dict(sorted(self.counts.items())),
                'unanswered_request_counts': {r:len(p) for r,p in sorted(self.pending.items()) if p},
                'status_observations': self.observations,
                'wrapped_transfer_anchors': self.anchors,
                'cryptographic_authorization_established': False}



class SettingsMigration:
    """Offline observation of the documented host-side migration selector.

    This is not a settings reader or a command sender. Export only version,
    capability/status fields, packet indices, and observed operation types.
    """
    def __init__(self):
        self.pending = None
        self.pairs = []

    def observe(self, packet, ep, msg):
        if msg[:1] != b'\xff' or msg[2:4] != b'\x00\x69':
            return
        operation = msg[1]
        if ep == 1 and operation in (2, 0x42):
            if len(msg) != 7 or self.pending is not None:
                raise ValueError('Malformed or overlapping settings migration request')
            self.pending = (packet, operation, msg[4:7])
        elif ep == 129 and operation == 0x82:
            if len(msg) != 9 or self.pending is None:
                raise ValueError('Malformed or unpaired settings migration response')
            request, kind, version = self.pending
            if packet < request or msg[4:7] != version or msg[7] not in (0, 1):
                raise ValueError('Inconsistent settings migration response')
            self.pairs.append({'request_packet': request, 'response_packet': packet,
                               'request_type': f'{kind:02x}',
                               'target_version': '.'.join(map(str, version)),
                               'capability_byte': msg[7], 'status_byte': msg[8]})
            self.pending = None
        else:
            raise ValueError('Unexpected settings migration direction or type')

    def report(self):
        if self.pending is not None:
            raise ValueError('Unanswered settings migration request')
        return {'pairs': self.pairs, 'settings_values_observed': False,
                'persistence_independently_verified': False}


def review(raw, references, *, control_timeline=False, phase_identity=False, component_validity=False, control_timing=False, component_observer=None, settings_migration=False, command_inventory=False):
    # Optional trusted offline observer runs only after the complete capture
    # and all reference hashes have been checked. The default report is unchanged.
    control_timeline = control_timeline or control_timing
    timestamps = {} if control_timing else None
    descriptors = descriptor_rows(records(raw))
    targets = [(i,k,p) for i,k,v,p in descriptors if v == 0x1C6E]
    if len(targets)!=3 or len({k for _,k,_ in targets})!=1 or [p for _,_,p in targets] != [0x1320,0x1321,0x1320]:
        raise ValueError('Expected one descriptor-scoped application/boot/application sequence')
    key=targets[0][1]
    if any(k==key and v!=0x1C6E for _,k,v,_ in descriptors):
        raise ValueError('Conflicting USB identity')
    scopes = {i:j for j,(i,_,_) in enumerate(targets)}
    phase = None
    buffers = {1:bytearray(),129:bytearray()}
    entries = defaultdict(list)
    acks = defaultdict(set)
    frame_counts = Counter(); report_counts = Counter(); ext = Counter(); packet_count = 0
    version = []
    control_events = []
    identity = [PhaseIdentity() for _ in range(3)] if phase_identity else None
    validity = [ComponentValidity() for _ in range(3)] if component_validity else None
    migration = [SettingsMigration() for _ in range(3)] if settings_migration else None
    if command_inventory:
        from xterra_capture_inventory import Inventory
        inventory = [Inventory() for _ in range(3)]
    else:
        inventory = None
    for i,k,ep,transfer,info,status,_,extra,data in records(raw, timestamps):
        packet_count=i
        if k != key:
            continue
        if i in scopes:
            if any(buffers.values()):
                raise ValueError('Incomplete frame at PID boundary')
            phase=scopes[i]
        if phase is None or transfer != 1 or not data:
            continue
        if status or extra or ep not in buffers or len(data)!=64 or info!=(ep>>7):
            raise ValueError('Unexpected interrupt payload')
        report_counts[phase,ep]+=1
        buf=buffers[ep]
        for byte in data:
            if byte:
                buf.append(byte)
                if len(buf)>16512:
                    raise ValueError('Overlong encoded message')
                continue
            if not buf:
                continue
            msg,w=decode_message(bytes(buf));buf.clear()
            frame_counts[phase,ep]+=1;ext[phase,ep]+=w==2
            if inventory is not None:
                inventory[phase].observe(ep,msg)
            if identity is not None:
                identity[phase].observe(ep, msg)
            if validity is not None:
                validity[phase].observe(i, ep, msg)
            if migration is not None:
                migration[phase].observe(i, ep, msg)
            if control_timeline and phase == 1:
                direction = 'out' if ep == 1 else 'in'
                kind = 'other'
                event = {'packet':i, 'direction':direction, 'kind':kind,
                         'shape':(msg[:2] if msg[:1]==b'\xf5' else msg[:4]).hex()+':'+str(len(msg))}
                if msg[:4] in (b'\xff\x42\x00\x4e', b'\xff\x82\x00\x4e'):
                    if len(msg) < 12 or msg[4:6] != b'\x2a\xf8':
                        raise ValueError('Unexpected Control Pod transfer shape')
                    off,n=struct.unpack_from('>IH',msg,6)
                    kind='put' if ep==1 else 'ack'
                    if (kind=='put' and (msg[:4]!=b'\xff\x42\x00\x4e' or len(msg)!=12+n)) or (kind=='ack' and (msg[:4]!=b'\xff\x82\x00\x4e' or len(msg)!=12)):
                        raise ValueError('Invalid Control Pod transfer direction or length')
                    event.update(kind=kind,offset=off,length=n)
                elif ep==129 and msg[:4]==b'\xff\x82\x00\x03' and len(msg)==9:
                    event['version']='.'.join(str(b) for b in msg[4:7])+'+'+str(int.from_bytes(msg[7:9],'big'))
                control_events.append(event)
            if ep==1:
                prefix = b'\xf4\x11\xff\x42\x00\x4e' if phase==0 else b'\xff\x42\x00\x4e'
                if phase in (0,1) and msg.startswith(prefix):
                    tail=msg[len(prefix):]; fid=tail[:2].hex()
                    if len(tail)<8 or fid not in IDS:
                        raise ValueError('Unknown file-put component')
                    off,n=struct.unpack_from('>IH',tail,2)
                    if len(tail)!=8+n:
                        raise ValueError('Chunk length mismatch')
                    entries[phase,fid].append((off,tail[8:]))
            else:
                prefix = b'\xf4\x21\xff\x82\x00\x4e' if phase==0 else b'\xff\x82\x00\x4e'
                if phase in (0,1) and msg.startswith(prefix):
                    tail=msg[len(prefix):]
                    if len(tail)==8 and tail[6:]==b'\0\0' and tail[:2].hex() in IDS:
                        acks[phase,tail[:2].hex()].add(int.from_bytes(tail[2:6],'big'))
                if phase==2 and msg.startswith(b'\xff\x82\x00\x03') and len(msg)==9:
                    version.append(msg[4:].hex())
    if any(buffers.values()):
        raise ValueError('Incomplete final frame')
    if set(entries)!={(0,'2b49'),(0,'2b4a'),(1,'2af8')}:
        raise ValueError('Unexpected file set')
    components=[]
    observed=[]
    for (p,fid),chunks in sorted(entries.items()):
        blob,unique,repeated,empty=reassemble(chunks)
        h=digest(blob)
        matches=[r['label'] for r in references if r['id']==IDS[fid] and r['body_sha256']==h and r['body_bytes']==len(blob)]
        if component_observer is not None:
            if not matches:
                raise ValueError("Unverified component for analysis")
            observed.append((matches[0], blob))
        end_offsets={o+len(b) for o,b in chunks if b}
        components.append({'phase':p,'component':IDS[fid],'file_id':fid,'bytes':len(blob),'sha256':h,
                           'reference_matches':matches,'unique_chunks':unique,'duplicate_chunks':repeated,
                           'empty_chunks':empty,'acknowledged_end_offsets':len(end_offsets & acks[p,fid]),
                           'all_chunk_ends_acknowledged':end_offsets <= acks[p,fid]})
    result = {'capture_sha256':digest(raw),'capture_bytes':len(raw),'packets':packet_count,
            'descriptor_phases':[{'packet':i,'pid':f'{p:04x}'} for i,_,p in targets],
            'phases':[{'pid':f'{p:04x}','hid_out':report_counts[j,1],'hid_in':report_counts[j,129],
                       'crc_valid_out':frame_counts[j,1],'crc_valid_in':frame_counts[j,129],
                       'extended_out':ext[j,1],'extended_in':ext[j,129]} for j,(_,_,p) in enumerate(targets)],
            'components':components,'final_version_response_data':sorted(set(version)),
            'all_reference_matches':all(c['reference_matches'] for c in components),'raw_payload_exported':False}
    if control_timeline:
        result['control_timeline']=review_control_events(control_events,targets[2][0])
    if control_timing:
        result['control_timing']=control_timing_summary(control_events,result['control_timeline'],timestamps)
    if identity is not None:
        result['phase_identity'] = [dict(pid=f'{pid:04x}', fields=tracker.report())
                                    for (_, _, pid), tracker in zip(targets, identity)]
    if validity is not None:
        result['component_validity'] = [dict(pid=f'{pid:04x}', **tracker.report())
                                        for (_, _, pid), tracker in zip(targets, validity)]
    if migration is not None:
        result['settings_migration'] = [dict(pid=f'{pid:04x}', **tracker.report())
                                        for (_, _, pid), tracker in zip(targets, migration)]
    if inventory is not None:
        result['command_inventory'] = [dict(pid=f'{pid:04x}', **tracker.report())
                                       for (_, _, pid), tracker in zip(targets, inventory)]
    for label, blob in observed:
        component_observer(label, blob)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('captures',type=Path,nargs='+')
    parser.add_argument('-o','--output',type=Path,required=True)
    parser.add_argument('--reference',type=Path,default=Path(__file__).with_name('xterra_inner_body_v057.json'))
    parser.add_argument('--control-timeline',action='store_true',help='Strict chronological Control Pod review')
    parser.add_argument('--phase-identity', action='store_true', help='Correlate non-private direct identity requests and replies')
    parser.add_argument('--component-validity', action='store_true', help='Review known status shape and wrapped transfer anchors')
    parser.add_argument('--control-timing',action='store_true',help='Measure elapsed host capture intervals for strict Control Pod timeline')
    parser.add_argument('--settings-migration', action='store_true', help='Review observed direct settings migration transactions only')
    args=parser.parse_args()
    refs=json.loads(args.reference.read_text())['records']
    results=[]
    for path in args.captures:
        with path.open('rb') as f:raw=f.read(LIMIT+1)
        results.append(review(raw,refs,control_timeline=args.control_timeline,phase_identity=args.phase_identity,component_validity=args.component_validity,control_timing=args.control_timing,settings_migration=args.settings_migration))
    args.output.write_text(json.dumps({'schema':1,'reference_sha256':digest(args.reference.read_bytes()),'captures':results},indent=2)+'\n')
    return 0 if all(r['all_reference_matches'] for r in results) else 1

if __name__=='__main__':
    raise SystemExit(main())
