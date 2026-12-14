import binascii
import unittest
from xterra_wire_review import ReportStream, decode_cobs, review
from xterra_version_transport import (encode_cobs, frame_reports, qualify,
    version_query, windows_input_payload, windows_output_report)
from test_xterra_wire_review import prefix, packet, framed


def logical(body):
    return body + binascii.crc_hqx(body, 0x1D0F).to_bytes(2, 'big')


def sample(ep, body):
    return b''.join(packet(r, ep, 1, ep >> 7) for r in frame_reports(logical(body)))


class TransportTests(unittest.TestCase):
    def test_cobs_lengths_and_zeros(self):
        for n in (0, 1, 62, 63, 64, 253, 254, 255, 256, 508):
            for raw in (b'a'*n, b'\0'*n, b'a'*n+b'\0', b'\0'+b'a'*n):
                self.assertEqual(decode_cobs(encode_cobs(raw)), raw)

    def test_all_logical_lengths(self):
        for n in range(256):
            raw = logical(bytes([n, 255]) + bytes(i % 256 for i in range(n)))
            stream = ReportStream()
            out = [x for r in frame_reports(raw) for x in stream.feed(r)]
            self.assertEqual(out, [raw])
            self.assertFalse(stream.incomplete)

    def test_maximum_encoded_length(self):
        raw = logical(b'\xff\xff'+b'a'*255)
        self.assertEqual(len(raw),259)
        self.assertEqual(len(encode_cobs(raw)),261)
        stream = ReportStream()
        self.assertEqual([x for r in frame_reports(raw) for x in stream.feed(r)], [raw])

    def test_frame_validation(self):
        for bad in (b'', b'\x03\xff\x02\0\x03\0\0', logical(b'\x04\xff\x02\0\x03')):
            with self.assertRaises(ValueError):
                frame_reports(bad)

    def test_report_id_convention(self):
        wire = bytes(range(64))
        self.assertEqual(windows_input_payload(windows_output_report(wire)), wire)
        for bad in (wire, b'\x01'+wire, b'\0'+wire+b'\0'):
            with self.assertRaises(ValueError):
                windows_input_payload(bad)
        with self.assertRaises(ValueError):
            windows_output_report(wire[:-1])

    def test_report_multiple_frames(self):
        body=b'\x03\xff\x02\0\x03'
        frame = logical(body)
        enc = framed(body)+b'\0'
        self.assertEqual(ReportStream().feed((enc*3).ljust(64,b'\0')), (frame,)*3)

    def test_atomic_rejection_and_reset(self):
        raw = logical(b'\x46\xff'+b'a'*70)
        a,b = frame_reports(raw)
        s=ReportStream()
        self.assertEqual(s.feed(a), ())
        self.assertTrue(s.incomplete)
        with self.assertRaises(ValueError):
            s.feed(bytes([b[0]^1])+b[1:])
        self.assertTrue(s.incomplete)
        s.reset()
        self.assertFalse(s.incomplete)
        self.assertEqual(s.feed(a), ())
        self.assertEqual(s.feed(b), (raw,))

    def test_bad_report_after_good_frame_atomic(self):
        s=ReportStream()
        enc=encode_cobs(version_query('direct'))+b'\0'
        with self.assertRaises(ValueError):
            s.feed((enc+b'\x02\0').ljust(64,b'\0'))
        self.assertFalse(s.incomplete)
        self.assertEqual(s.feed(enc.ljust(64,b'\0')), (version_query('direct'),))

    def test_length_and_overlong(self):
        s=ReportStream()
        with self.assertRaises(ValueError):s.feed(b'\0'*63)
        for _ in range(4):s.feed(b'\x01'*64)
        with self.assertRaises(ValueError):s.feed(b'\x01'*64)
        s.reset()
        self.assertFalse(s.incomplete)

    def test_version_query_independent_fixture(self):
        for route,body in [('direct',b'\x03\xff\x02\0\x03'),('wrapped',b'\x05\xf4\x11\xff\x02\0\x03')]:
            self.assertEqual(frame_reports(version_query(route)), ((framed(body)+b'\0').ljust(64,b'\0'),))
        with self.assertRaises(ValueError):version_query('control_f5')

    def test_report_callback_validated_capture(self):
        cap=prefix()+sample(1,b'\x03\xff\x02\0\x03')
        reports=[]
        with self.assertRaises(ValueError):review(cap+b'bad',report_sink=lambda *a:reports.append(a))
        self.assertEqual(reports,[])
        review(cap,report_sink=lambda *a:reports.append(a))
        self.assertEqual(reports,[(3,1,frame_reports(version_query('direct'))[0])])

    def test_version_qualification(self):
        cap=prefix()+sample(1,b'\x03\xff\x02\0\x03')+sample(129,b'\x08\xff\x82\0\x03\x01\x4f\0xy')
        cap+=sample(1,b'\x05\xf4\x11\xff\x02\0\x03')+sample(129,b'\x0a\xf4\x21\xff\x82\0\x03\x03\x03\x04xy')
        r=qualify(cap)
        self.assertEqual(r['version_candidates'],{'direct':'1.79.0','wrapped':'3.3.4'})
        self.assertEqual(r['version_queries_exact'],2)
        self.assertEqual(r['outbound_exact_reports'],2)
        self.assertFalse(r['native_io'])
        self.assertNotIn('xy',str(r))

    def test_incomplete_capture_rejected(self):
        cap=prefix()+packet(b'\x01'*64,129,1,1)
        with self.assertRaises(ValueError):qualify(cap)

if __name__=='__main__':unittest.main()
