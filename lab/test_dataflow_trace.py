import unittest
from pathlib import Path
from dataflow_trace import direct_call, messages, inspect

class TestDataflow(unittest.TestCase):
    def test_exact_call(self):
        self.assertTrue(direct_call([(0x100,'call 0x200')],0x100,0x200))
    def test_wrong_address(self):
        self.assertFalse(direct_call([(0x101,'call 0x200')],0x100,0x200))
    def test_wrong_target(self):
        self.assertFalse(direct_call([(0x100,'call 0x201')],0x100,0x200))
    def test_message(self):
        self.assertEqual(messages([(1,'mov eax,0x1000')],b'Firmware message\0',0x1000),[{'va':'0x1','message':'Firmware message'}])
    def test_message_outside(self):
        self.assertEqual(messages([(1,'mov eax,0xfff')],b'Firmware message\0',0x1000),[])
    def test_non_printable(self):
        self.assertEqual(messages([(1,'mov eax,0x1000')],b'Firmware\xffmessage\0',0x1000),[])
    def test_hash_mismatch(self):
        with self.assertRaisesRegex(ValueError,'input changed'):
            inspect(Path(__file__),{'sha256':'bad'},{'sha256':'bad'})
