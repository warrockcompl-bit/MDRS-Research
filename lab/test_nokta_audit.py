import struct, unittest
from nokta_audit import cabinet,cil_body,audit_updater
class FakePE:
    def off(self,rva):return rva
class TestNoktaAudit(unittest.TestCase):
    def test_cabinet(self):
        b=bytearray(36);b[:4]=b'MSCF';struct.pack_into('<I',b,8,36);self.assertEqual(cabinet(b'prefix'+b),(bytes(b),6))
    def test_bad_cabinet(self):
        with self.assertRaises(ValueError):cabinet(b'MSCF')
    def test_duplicate_cabinet(self):
        b=bytearray(40);b[:4]=b'MSCF';b[-4:]=b'MSCF';struct.pack_into('<I',b,8,40)
        with self.assertRaises(ValueError):cabinet(b)
    def test_tiny(self):self.assertEqual(cil_body(b'\x06\x2a',FakePE(),0),b'\x2a')
    def test_fat(self):
        b=struct.pack('<HHII',0x3003,1,2,0)+b'\x00\x2a';self.assertEqual(cil_body(b,FakePE(),0),b'\x00\x2a')
    def test_truncated(self):
        with self.assertRaises(ValueError):cil_body(b'\x0e\x2a',FakePE(),0)
    def test_unknown(self):
        with self.assertRaises(ValueError):audit_updater(b'fake')
