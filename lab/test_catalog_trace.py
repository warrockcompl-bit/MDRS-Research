import struct
import unittest
from catalog_trace import relocations,mov_stack_refs,references

class CatalogTests(unittest.TestCase):
    def test_relocation_types(self):
        b=struct.pack('<IIHH',0x1000,12,0x3020,0x0040)
        self.assertEqual(relocations(b,0x400000),{0x401020})
    def test_truncated_relocation(self):
        with self.assertRaises(ValueError):relocations(b'\0'*7,0)
    def test_invalid_size(self):
        with self.assertRaises(ValueError):relocations(struct.pack('<II',0,6),0)
    def test_exact_mov(self):
        data=b'\xc7\x04\x24'+struct.pack('<I',0x2000)
        self.assertEqual(len(mov_stack_refs(data,0x1000,0x2000,{0x1003})),1)
        self.assertEqual(mov_stack_refs(data,0x1000,0x2000,set()),[])
    def test_stack_displacement(self):
        data=b'\xc7\x44\x24\x08'+struct.pack('<I',0x2000)
        self.assertEqual(mov_stack_refs(data,0x1000,0x2000,{0x1004})[0]['stack_displacement'],8)
    def test_suffix_not_counted(self):
        raw=b'abcfield\0field\0';data=b'\xc7\x04\x24'+struct.pack('<I',0x2003)
        self.assertEqual(references(raw,0x2000,data,0x1000,{0x1003},'field'),[])
