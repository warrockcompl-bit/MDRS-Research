import unittest
from package_identity import differing_offsets, compare_headers

class MetadataTest(unittest.TestCase):
    def test_equal(self):self.assertEqual(differing_offsets(b'ab',b'ab'),[])
    def test_difference(self):self.assertEqual(differing_offsets(b'ab',b'ac'),[1])
    def test_length(self):
        with self.assertRaises(ValueError):differing_offsets(b'a',b'')
    def test_crc_only(self):
        a=bytes(88);b=bytearray(a);b[16]=1;b[87]=2
        self.assertTrue(compare_headers(a,b)['only_crc_fields_differ'])
    def test_other_field(self):
        a=bytes(88);b=bytearray(a);b[51]=1;b[16]=2
        r=compare_headers(a,b);self.assertFalse(r['only_crc_fields_differ']);self.assertEqual(r['non_crc_differing_offsets'],[51])
    def test_identical_not_crc_change(self):self.assertFalse(compare_headers(bytes(88),bytes(88))['only_crc_fields_differ'])
    def test_wrong_header(self):
        with self.assertRaises(ValueError):compare_headers(bytes(87),bytes(87))
if __name__=='__main__':unittest.main()
