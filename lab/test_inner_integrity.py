import unittest
from inner_integrity import crc_table, raw_crc, validate_prefix

class InnerIntegrityTests(unittest.TestCase):
    def test_table(self):
        t=crc_table(); self.assertEqual(len(t),256); self.assertEqual(t[:4],(0,0x77073096,0xee0e612c,0x990951ba))
    def test_reference(self):
        self.assertEqual(raw_crc(b'123456789'),0x2dfd2d88)
    def test_empty(self): self.assertEqual(raw_crc(b''),0)
    def test_all_lengths(self):
        for n in (21,53,40):
            with self.subTest(n=n):
                p=bytes(range(n-4)); self.assertTrue(validate_prefix(p+raw_crc(p).to_bytes(4,'big'),n))
    def test_corrupt(self):
        p=bytes(range(17)); h=p+raw_crc(p).to_bytes(4,'big'); self.assertFalse(validate_prefix(bytes([1])+h[1:],21))
    def test_bad_size(self):
        self.assertFalse(validate_prefix(bytes(20),21)); self.assertFalse(validate_prefix(bytes(22),21)); self.assertFalse(validate_prefix(bytes(4),4))
    def test_byte_order(self):
        p=bytes(range(36)); self.assertFalse(validate_prefix(p+raw_crc(p).to_bytes(4,'little'),40))
