import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xterra_session_review import Message
from xterra_status_review import component_status, summarize, verify


class StatusReviewTests(unittest.TestCase):
    def test_big_endian_fields(self):
        self.assertEqual(component_status(bytes.fromhex('0112345678abcdef01')),
                         {'status':True,'valid_flags':0x12345678,'valid_mask':0xabcdef01,
                          'flags_equal_mask':False,'missing_mask_bits':0xabcdef01 & ~0x12345678})

    def test_zero_status(self):
        self.assertFalse(component_status(bytes(9))['status'])

    def test_nonzero_status(self):
        self.assertTrue(component_status(b'\xff'+bytes(8))['status'])

    def test_exact_width(self):
        for n in (0,1,4,8,10):
            with self.subTest(n=n), self.assertRaises(ValueError):
                component_status(bytes(n))

    def test_mask_diagnostics_not_authorization(self):
        s=component_status(bytes.fromhex('010000000700000003'))
        self.assertEqual(s['missing_mask_bits'],0)
        self.assertFalse(s['flags_equal_mask'])
        self.assertNotIn('authorized',s)

    def test_wrong_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'host.exe';path.write_bytes(b'wrong')
            with self.assertRaisesRegex(ValueError,'Different host build'):
                verify(path)

    def test_capture_mapping_privacy_and_events(self):
        def msg(n,route,kind,selector,payload=b''):
            return Message(n,1 if kind=='request' else 129,b'',route,kind,selector,payload)
        messages=[msg(1,'direct','request',0x52),msg(2,'direct','response',0x52,b'abc'),
                  msg(3,'wrapped','request',0x6f),msg(4,'wrapped','response',0x6f,bytes.fromhex('010000000300000003')),
                  msg(5,'wrapped','event',0x6f,b'xxxx'),msg(6,'control_f5','request',0x42,b'x'),
                  msg(7,'control_f5','response',0x42,b'y')]
        old=[{'selector':'006F','command':'UpgradeableComponentValidityCommand'}]
        with patch('xterra_status_review.read_session',return_value=({'capture_sha256':'test'},messages)):
            r=summarize(b'',old)
        self.assertEqual(r['named_pairs'],2)
        self.assertEqual(r['pairs'],3)
        self.assertEqual(r['transactions'][0]['command'],'UserLoginStatusCommand')
        self.assertTrue(r['transactions'][0]['three_byte_layout_matches'])
        self.assertTrue(r['transactions'][1]['component_status']['flags_equal_mask'])
        self.assertIsNone(r['transactions'][2]['command'])
        self.assertEqual(r['validity_event_payload_sizes'],[4])
        self.assertEqual(r['event_semantics'],'not established')
        self.assertNotIn('abc',str(r))
        self.assertNotIn('xxxx',str(r))
        self.assertFalse(r['native_command_io'])

    def test_login_status_width_mismatch(self):
        msgs=[Message(1,1,b'','direct','request',0x52,b''),Message(2,129,b'','direct','response',0x52,b'ab')]
        with patch('xterra_status_review.read_session',return_value=({'capture_sha256':'test'},msgs)):
            r=summarize(b'',[])
        self.assertFalse(r['transactions'][0]['three_byte_layout_matches'])
