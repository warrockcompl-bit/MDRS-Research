import struct
import unittest
from integrity_audit import raw_crc,header_crc,package_integrity,pointer_refs


def fixture():
    data=b'123456789'
    block=bytearray(b'MLBBTMTRCP01'+struct.pack('<II',len(data),raw_crc(data))+b'test'.ljust(68,b'\0'))
    struct.pack_into('<I',block,84,raw_crc(block[:84]))
    head=bytearray((b'MLBF'+struct.pack('<II',1,256+len(block)+len(data))+b'MLBv3 Binary Packager'.ljust(64,b'\0')+struct.pack('<I',3)).ljust(256,b'\0'))
    struct.pack_into('<I',head,188,raw_crc(head[:188]))
    return head+block+data

class TestIntegrity(unittest.TestCase):
    def test_crc_vector(self): self.assertEqual(raw_crc(b'123456789'),0x2dfd2d88)
    def test_header_bounds(self):
        with self.assertRaises(ValueError):header_crc(b'abc',0,3)
    def test_valid(self):
        p=package_integrity(fixture())[0];self.assertTrue(p['main_header_crc']['pass']);self.assertTrue(p['components'][0]['header_crc']['pass']);self.assertTrue(p['components'][0]['payload_crc_pass'])
    def test_main_header_mutation(self):
        d=fixture();d[80]^=1;p=package_integrity(d)[0];self.assertFalse(p['main_header_crc']['pass']);self.assertTrue(p['components'][0]['header_crc']['pass'])
    def test_component_header_mutation(self):
        d=fixture();d[256+24]^=1;p=package_integrity(d)[0];self.assertTrue(p['main_header_crc']['pass']);self.assertFalse(p['components'][0]['header_crc']['pass']);self.assertTrue(p['components'][0]['payload_crc_pass'])
    def test_payload_mutation(self):
        d=fixture();d[-1]^=1;p=package_integrity(d)[0];self.assertTrue(p['components'][0]['header_crc']['pass']);self.assertFalse(p['components'][0]['payload_crc_pass'])
    def test_pointer_refs(self):
        ptr=struct.pack('<I',0x12345678);d=ptr+b'X'+ptr
        self.assertEqual(pointer_refs(d,0x1000,0x12345678),[0x1000,0x1005]);self.assertEqual(pointer_refs(d,0x1000,0x12345678,True),[0x1000])
