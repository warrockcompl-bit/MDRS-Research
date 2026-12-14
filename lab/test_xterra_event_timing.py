import struct
import unittest
from xterra_event_timing import summarize
from xterra_wire_review import review, timestamp_units
from test_xterra_wire_review import prefix, block
from test_xterra_session_review import report


def timed(raw, *, stamps=None, resolution=None):
    out = bytearray()
    pos = i = 0
    while pos < len(raw):
        kind, length = struct.unpack_from('<II',raw,pos)
        body = bytearray(raw[pos+8:pos+length-4])
        pos += length
        if kind == 1 and resolution is not None:
            body += struct.pack('<HHB3xHH',9,1,resolution,0,0)
        if kind == 6:
            tick = stamps[i] if stamps is not None else i*1000
            struct.pack_into('<II',body,4,tick>>32,tick&0xffffffff)
            i += 1
        out += block(kind,body)
    return bytes(out)


def session():
    e = report(129,b'\xf4\x21\xff\x83\x00\x6eX')
    req = report(1,b'\xf4\x11\xff\x02\x00\x6e')
    resp = report(129,b'\xf4\x21\xff\x82\x00\x6eX')
    return prefix()+e+req+resp+e


class TimingTests(unittest.TestCase):
    def test_default_and_latency(self):
        s = summarize(timed(session()))
        self.assertEqual(s['timestamp_ticks_per_second'],1000000)
        self.assertEqual(s['response_latency']['median_ms'],1)
        self.assertEqual(s['capture_duration_ms'],5)

    def test_event_partition(self):
        s = summarize(timed(session()))
        self.assertEqual(s['events_before_first_observed_request'],1)
        self.assertEqual(s['events_after_last_matched_response'],1)
        g = s['event_groups'][0]
        self.assertEqual((g['count'],g['distinct_payloads'],g['same_route_response_matches']),(2,1,2))
        self.assertEqual(g['interarrival']['median_ms'],3)

    def test_nanoseconds(self):
        s=summarize(timed(session(),resolution=9))
        self.assertEqual(s['response_latency']['median_ms'],.001)

    def test_binary_resolution(self):
        s=summarize(timed(session(),resolution=128+10))
        self.assertEqual(s['response_latency']['median_ms'],976.5625)

    def test_large_absolute_ticks(self):
        s=summarize(timed(session(),stamps=[(1<<63)+i for i in range(6)]))
        self.assertEqual(s['response_latency']['median_ms'],.001)

    def test_same_timestamp(self):
        s=summarize(timed(session(),stamps=[1]*6))
        self.assertEqual(s['response_latency']['median_ms'],0)

    def test_regression_and_no_callback_on_invalid_timing(self):
        r=timed(session(),stamps=[0,1,2,3,2,5]); got=[]
        self.assertEqual(review(r)['crc_valid_frames'],4)
        with self.assertRaises(ValueError):
            review(r,frame_sink=lambda *a:got.append(a),timing_sink=lambda *a:got.append(a))
        self.assertEqual(got,[])

    def test_bad_options(self):
        opt=struct.pack('<HHB3x',9,1,6)
        for b in [opt+opt, opt[:-1], struct.pack('<HH',9,0),struct.pack('<HH',0,1)+b'\0'*4]:
            with self.subTest(b=b),self.assertRaises(ValueError):timestamp_units(b'\0'*8+b)

    def test_no_requests(self):
        s=summarize(timed(prefix()+report(129,b'\xff\x83\0\x6eX')))
        self.assertIsNone(s['response_latency'])
        self.assertIsNone(s['events_before_first_observed_request'])
        self.assertIsNone(s['event_groups'][0]['interarrival'])

    def test_payload_not_exported_and_route_specific(self):
        raw=prefix()+report(1,b'\xff\x02\0\x6e')+report(129,b'\xff\x82\0\x6eSECRET')+report(129,b'\xf4\x21\xff\x83\0\x6eSECRET')
        s=summarize(timed(raw))
        self.assertNotIn('SECRET',str(s))
        self.assertEqual(s['event_groups'][0]['same_route_response_matches'],0)

if __name__=='__main__':unittest.main()
