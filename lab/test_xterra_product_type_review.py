import tempfile
import unittest
from pathlib import Path
from xterra_product_type_review import product_fields, summarize_messages, verify_host
from xterra_session_review import Message


def m(packet, route, kind, selector, payload=b''):
    return Message(packet, 1 if kind=='request' else 129, b'', route, kind, selector, payload)


class ProductTypeReviewTests(unittest.TestCase):
    def test_big_endian(self):
        self.assertEqual(product_fields(bytes.fromhex('123456789abc')), [0x1234,0x5678,0x9abc])

    def test_unsigned_extremes(self):
        self.assertEqual(product_fields(bytes.fromhex('00008000ffff')), [0,32768,65535])

    def test_invalid_length(self):
        for n in (0,1,2,3,4,5,7,8,255):
            with self.subTest(n=n), self.assertRaises(ValueError):
                product_fields(bytes(n))

    def test_distinct_routes(self):
        trace = [m(1,'direct','request',0x14),m(2,'wrapped','request',0x14),
                 m(3,'wrapped','response',0x14,b'\0\1\0\2\0\3'),
                 m(4,'direct','response',0x14,b'\0\4\0\5\0\6')]
        r=summarize_messages(trace)
        self.assertEqual([x['fields_u16be'] for x in r['product_type_responses']],[[4,5,6],[1,2,3]])
        self.assertEqual(r['unresolved_frames'],0)

    def test_other_payloads_excluded(self):
        trace=[m(1,'direct','request',0x11),m(2,'direct','response',0x11,b'private'),
               m(3,'wrapped','event',0x14,b'private')]
        r=summarize_messages(trace)
        self.assertEqual(r['product_type_responses'],[])
        self.assertNotIn('private',str(r))

    def test_incomplete_exchange(self):
        r=summarize_messages([m(1,'direct','request',0x14)])
        self.assertEqual(r['product_type_responses'],[])
        self.assertEqual(r['unresolved_frames'],1)

    def test_malformed_response(self):
        with self.assertRaises(ValueError):
            summarize_messages([m(1,'direct','request',0x14),m(2,'direct','response',0x14,b'bad')])

    def test_wrong_host(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'host.exe';p.write_bytes(b'wrong')
            with self.assertRaisesRegex(ValueError,'Different host build'):
                verify_host(p)
