#!/usr/bin/env python3
"""Read-only aggregate inventory for factory updates and ordinary X-TERRA USB.

No device I/O, commands, firmware bytes, identifiers or message payload export.
Factory mode reuses the established validated decoder; ordinary mode requires
observed target enumeration and reports only observed HID payloads.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
from xterra_update_capture import records, descriptor_rows, decode_message, digest, review
from xterra_wire_review import LIMIT


class Inventory:
    def __init__(self):
        self.shapes = Counter()
        self.totals = Counter()
        self.maxima = Counter()

    def observe(self, ep, msg):
        if ep not in (1, 129) or not msg:
            raise ValueError('Invalid logical message')
        direction = 'out' if ep == 1 else 'in'
        if len(msg) >= 4 and msg[:1] == b'\xff':
            route, header, size = 'direct', msg[:4].hex(), len(msg)-4
        elif len(msg) >= 6 and msg[:3] in (b'\xf4\x11\xff', b'\xf4\x21\xff'):
            route, header, size = 'wrapped', msg[2:6].hex(), len(msg)-6
        else:
            # Never include bytes from an unrecognized protocol or payload.
            route, header, size = 'other', 'unclassified', len(msg)
        self.shapes[direction, route, header, size] += 1
        self.totals[direction, 'messages'] += 1
        self.totals[direction, 'logical_bytes'] += len(msg)
        self.maxima[direction] = max(self.maxima[direction], len(msg))

    def report(self):
        return {'directions': {d: {'messages': self.totals[d,'messages'],
                                   'logical_bytes': self.totals[d,'logical_bytes'],
                                   'max_message_bytes': self.maxima[d]}
                               for d in ('out','in')},
                'shapes': [dict(direction=d, route=r, header=h, payload_bytes=n, count=c)
                           for (d,r,h,n),c in sorted(self.shapes.items())],
                'raw_payload_exported': False}


def ordinary_capture(raw):
    targets = [(i,k,p) for i,k,v,p in descriptor_rows(records(raw)) if v == 0x1C6E]
    if len(targets) != 1 or targets[0][2] != 0x1320:
        raise ValueError('Expected exactly one ordinary Minelab PID 1320 enumeration; start capture before plugging in')
    first, key, pid = targets[0]
    if any(k == key and v != 0x1C6E for _,k,v,_ in descriptor_rows(records(raw))):
        raise ValueError('Conflicting target identity')
    inventory = Inventory()
    buffers = {1:bytearray(),129:bytearray()}
    packets = 0
    for i,k,ep,transfer,info,status,_,extra,data in records(raw):
        packets=i
        if k != key or i <= first or transfer != 1 or not data:
            continue
        if status or extra or ep not in buffers or len(data)!=64 or info!=(ep>>7):
            raise ValueError('Unexpected interrupt payload')
        buf=buffers[ep]
        for byte in data:
            if byte:
                buf.append(byte)
                if len(buf)>16512:
                    raise ValueError('Overlong encoded message')
            elif buf:
                msg,_=decode_message(bytes(buf));buf.clear()
                inventory.observe(ep,msg)
    if any(buffers.values()):
        raise ValueError('Incomplete final logical message')
    result=inventory.report()
    outbound=result['directions']['out']['messages']
    inbound=result['directions']['in']['messages']
    result.update(capture_sha256=digest(raw), packets=packets, pid=f'{pid:04x}',
                  observation=('NO_LOGICAL_MESSAGES' if not outbound and not inbound
                               else 'INBOUND_WITHOUT_CAPTURED_OUTBOUND' if inbound and not outbound
                               else 'LOGICAL_MESSAGES_OBSERVED'),
                  detection_telemetry_established=False)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('factory','ordinary'))
    parser.add_argument('captures', nargs='+', type=Path)
    parser.add_argument('-o','--output',required=True,type=Path)
    args=parser.parse_args()
    results=[]
    refs=json.loads(Path(__file__).with_name('xterra_inner_body_v057.json').read_text())['records']
    for path in args.captures:
        with path.open('rb') as f:raw=f.read(LIMIT+1)
        if args.mode=='factory':
            item=review(raw,refs,command_inventory=True)
            if not item['all_reference_matches']:
                raise ValueError('Unverified factory capture')
            results.append({'capture_sha256':item['capture_sha256'],'packets':item['packets'],
                            'phases':item['command_inventory']})
        else:
            results.append(ordinary_capture(raw))
    args.output.write_text(json.dumps({'schema':1,'mode':args.mode,'captures':results},indent=2)+'\n')
    return 0

if __name__=='__main__':
    raise SystemExit(main())
