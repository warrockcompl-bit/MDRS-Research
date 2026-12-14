import struct, unittest
from nokta_layout import capacity, distribution, lag_screen, analyze_image

class TestNoktaLayout(unittest.TestCase):
    def test_uniform(self):
        r=distribution(bytes(range(256))*4)
        self.assertEqual(r['entropy'],8);self.assertEqual(r['uniform_chi_square'],0)
    def test_empty(self):
        with self.assertRaises(ValueError):distribution(b'')
    def test_repeat(self):
        self.assertEqual(lag_screen(b'abababa',2)['matches'],5)
    def test_bad_lag(self):
        with self.assertRaises(ValueError):lag_screen(b'abc',3)
    def test_capacity(self):
        self.assertEqual(capacity(138912)['payload_excess_bytes'],7840)
        self.assertEqual(capacity(138912,reserved=16384)['payload_excess_bytes'],24224)
    def test_bad_capacity(self):
        with self.assertRaises(ValueError):capacity(4,128,128)
    def test_image(self):
        data=bytes(range(256))*2;image=struct.pack('<HI',0x9221,len(data))+bytes(26)+data
        r=analyze_image(image,400)
        self.assertEqual(r['capacity_boundary_screen']['tail']['bytes'],112)
    def test_truncated(self):
        with self.assertRaises(ValueError):analyze_image(struct.pack('<HI',0x9221,100)+bytes(26))
