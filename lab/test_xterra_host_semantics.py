import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xterra_host_semantics import require, verify_host, summarize_capture, WITNESSES
from xterra_session_review import Message

class HostSemantics(unittest.TestCase):
    def test_instruction_witness(self):
        self.assertEqual(require({10:'call eax'},10,'call eax')['va'],'0xa')
    def test_wrong_instruction(self):
        with self.assertRaises(ValueError): require({10:'jmp eax'},10,'call eax')
    def test_missing_instruction(self):
        with self.assertRaises(ValueError): require({},10,'call eax')
    def test_unpinned_exe(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'host.exe'; p.write_bytes(b'wrong')
            with self.assertRaisesRegex(ValueError,'Different host build'): verify_host(p)
    def test_unique_witnesses(self):
        self.assertEqual(len(WITNESSES),len({w[0] for w in WITNESSES}))
        self.assertEqual(len(WITNESSES),len({w[1] for w in WITNESSES}))
    def test_capture_mapping_and_privacy(self):
        host=[{'selector':f'{w[0]:04X}','command':w[1]} for w in WITNESSES]
        def msg(n,route,kind,selector,payload=b''):
            return Message(n,1 if kind=='request' else 129,b'',route,kind,selector,payload)
        messages=[msg(1,'direct','request',0x23),msg(2,'direct','response',0x23,b'\x03'),
                  msg(3,'direct','request',0x11),msg(4,'direct','response',0x11,b'SERIAL_PRIVATE'),
                  msg(5,'direct','request',0x38),msg(6,'direct','response',0x38,b'UVC_PRIVATE'),
                  msg(7,'wrapped','event',0x6e,b'\x01'),
                  msg(8,'wrapped','request',0x52),msg(9,'wrapped','response',0x52,b'abc'),
                  msg(10,'control_f5','request',0x23),msg(11,'control_f5','response',0x23,b'\x01')]
        with patch('xterra_host_semantics.read_session',return_value=({'capture_sha256':'test'},messages)):
            r=summarize_capture(b'',host)
        self.assertEqual(r['named_pairs'],3)
        self.assertEqual(r['pairs'],5)
        self.assertEqual(r['transactions'][0]['reported_byte'],3)
        self.assertNotIn('reported_byte',r['transactions'][1]);self.assertNotIn('reported_byte',r['transactions'][2])
        self.assertIsNone(r['transactions'][3]['command']);self.assertIsNone(r['transactions'][4]['command'])
        self.assertEqual(r['events'][0]['event_semantics'],'not established')
        self.assertNotIn('PRIVATE',str(r))
        self.assertFalse(r['raw_payload_exported'])
