import unittest,struct
from nokta_recovery_audit import candidate_records, compressed_uint, user_strings, diagnostics, kind

class TestRecoveryAudit(unittest.TestCase):
    def test_header(self):
        h=struct.pack('<HII5H',0x9221,4,0,13,1,3,7,1)+bytes(12)
        self.assertEqual(candidate_records(b'xx'+h+b'abcd')[0]['offset'],2)
    def test_truncated(self):
        h=struct.pack('<HII5H',0x9221,4,0,13,1,3,7,1)+bytes(12)
        self.assertEqual(candidate_records(h+b'a'),[])
    def test_wrong_model(self):
        h=struct.pack('<HII5H',0x9221,4,0,99,1,3,7,1)+bytes(12)
        self.assertEqual(candidate_records(h+b'abcd'),[])
    def test_compressed(self):
        self.assertEqual(compressed_uint(b'\x81\x00',0),(256,2))
        self.assertEqual(compressed_uint(b'\xc0\x01\x00\x00',0),(65536,4))
    def test_invalid_compressed(self):
        for data in (b'',b'\x80',b'\xff'):
            with self.assertRaises(ValueError):compressed_uint(data,0)
    def test_strings(self):self.assertEqual(user_strings(b'\x00\x03A\x00\x00\x00'),{1:'A'})
    def test_bad_strings(self):
        for data in (b'X',b'\x00\x05A\x00\x00',b'\x00\x02A\x00'):
            with self.assertRaises(ValueError):user_strings(data)
    def test_unknown(self):
        with self.assertRaises(ValueError):diagnostics(b'unknown')
    def test_kind(self):self.assertEqual(kind(b'MZabc'),'MZ executable or driver')
