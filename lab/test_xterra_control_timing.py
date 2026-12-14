import struct
import unittest
from xterra_update_capture import records, review, review_control_events, control_timing_summary, digest
from test_xterra_update_capture import descriptor, hid, put, prefix
from test_xterra_control_timeline import sequence


def stamped(raw, increment=5000):
    out = bytearray(raw)
    pos = count = 0
    while pos < len(out):
        kind, size = struct.unpack_from('<II', out, pos)
        if kind == 6:
            count += 1
            ts = 2**40 + count*increment
            struct.pack_into('<II',out,pos+12,ts>>32,ts&0xffffffff)
        pos += size
    return bytes(out)


class ControlTiming(unittest.TestCase):
    def test_exact_intervals(self):
        events=sequence()
        timeline=review_control_events(events,10)
        times={1:0,2:5000,3:6000,4:8000,10:15000}
        result=control_timing_summary(events,timeline,times)
        self.assertEqual(result['data_ack_elapsed']['median'],5000)
        self.assertEqual(result['terminal_ack_elapsed'],2000)
        self.assertEqual(result['terminal_ack_to_application_descriptor'],7000)
        self.assertFalse(result['absolute_timestamps_exported'])
        self.assertFalse(result['device_execution_time_established'])

    def test_reversed_ack(self):
        events=sequence()
        with self.assertRaises(ValueError):
            control_timing_summary(events,review_control_events(events,10),{1:5,2:4,3:6,4:8,10:9})

    def test_reversed_interpair(self):
        events=sequence()
        with self.assertRaises(ValueError):
            control_timing_summary(events,review_control_events(events,10),{1:1,2:5,3:4,4:8,10:9})

    def test_unrelated_reversal_reported(self):
        events=sequence()
        r=control_timing_summary(events,review_control_events(events,10),{1:1,2:2,3:3,4:4,5:7,6:6,10:10})
        self.assertEqual(r['capture_order_reversals'],1)

    def test_high_word_and_default_resolution(self):
        ts={}
        rows=list(records(stamped(prefix()+descriptor(0x1321)),ts))
        self.assertEqual(len(rows),len(ts))
        self.assertEqual(ts[1],2**40+5000)

    def test_signed_interface_timestamp_offset(self):
        raw=stamped(prefix())
        pos=0
        while pos<len(raw):
            k,s=struct.unpack_from('<II',raw,pos)
            if k==1:
                body=raw[pos+8:pos+s-4]+struct.pack('<HHq',14,8,-2)
                n=len(body)+12
                raw=raw[:pos]+struct.pack('<II',1,n)+body+struct.pack('<I',n)+raw[pos+s:]
                break
            pos+=s
        ts={};list(records(raw,ts))
        self.assertEqual(ts[1],2**40+5000-2000000)

    def test_other_resolution_rejected(self):
        raw=prefix()
        # Insert a valid explicit nanosecond option in the interface block.
        pos=0
        while pos<len(raw):
            k,s=struct.unpack_from('<II',raw,pos)
            if k==1:
                body=raw[pos+8:pos+s-4]+struct.pack('<HHB3x',9,1,9)
                n=len(body)+12
                raw=raw[:pos]+struct.pack('<II',1,n)+body+struct.pack('<I',n)+raw[pos+s:]
                break
            pos+=s
        with self.assertRaises(ValueError): list(records(raw,{}))

    def test_integration_opt_in(self):
        a,b,c=b'a'*32,b'b'*32,b'c'*120
        cap=stamped(prefix()+put('2b49',a)+put('2b4a',b)+descriptor(0x1321)
            +put('2af8',c,1)+put('2af8',b'',1,len(c))+hid(bytes.fromhex('ff420005'))+descriptor(0x1320))
        refs=[{'id':k,'label':k,'body_sha256':digest(v),'body_bytes':len(v)} for k,v in [('TMTRGLA1',a),('TMTRGLN1',b),('TMTRCP01',c)]]
        before=review(cap,refs,control_timeline=True)
        after=review(cap,refs,control_timing=True)
        timing=after.pop('control_timing')
        self.assertEqual(before,after)
        self.assertEqual(timing['data_ack_elapsed']['median'],5000)
        self.assertEqual(timing['terminal_ack_to_final_control_request'],5000)
