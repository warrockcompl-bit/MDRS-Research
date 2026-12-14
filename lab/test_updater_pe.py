import struct, unittest
from updater_pe import PE, compare

def fixture():
    d=bytearray(1024);d[:2]=b'MZ';struct.pack_into('<I',d,60,128);d[128:132]=b'PE\0\0';struct.pack_into('<HHIIIHH',d,132,0x14c,1,0,0,0,224,0)
    o=152;struct.pack_into('<H',d,o,0x10b);struct.pack_into('<I',d,o+28,0x400000);struct.pack_into('<I',d,o+60,512);struct.pack_into('<I',d,o+92,16)
    struct.pack_into('<8sIIII',d,o+224,b'.text',128,0x1000,512,512)
    return d
class TestPE(unittest.TestCase):
    def test_section(self):
        p=PE(fixture());self.assertEqual(p.off(0x100a),522);self.assertEqual(p.exports(),[]);self.assertEqual(p.imports(),{})
    def test_bad_magic(self):
        with self.assertRaises(ValueError): PE(b'not pe')
    def test_out_of_bounds(self):
        d=fixture();struct.pack_into('<I',d,152+224+16,1024)
        with self.assertRaises(ValueError): PE(d)
    def test_bad_rva(self):
        with self.assertRaises(ValueError): PE(fixture()).off(0x3000)
    def test_export(self):
        d=fixture();struct.pack_into('<II',d,152+96,0x1000,128);struct.pack_into('<I',d,512+24,1);struct.pack_into('<I',d,512+32,0x1040);struct.pack_into('<I',d,576,0x1050);d[592:600]=b'hid_read';self.assertEqual(PE(d).exports(),['hid_read'])
    def test_import(self):
        d=fixture();struct.pack_into('<II',d,152+104,0x1000,40);struct.pack_into('<IIIII',d,512,0x1040,0,0,0x1060,0x1040);struct.pack_into('<II',d,576,0x1080,0);d[608:615]=b'test.dll'[:7];d[608:616]=b'test.dll';d[642:646]=b'Func';self.assertEqual(PE(d).imports(),{'test.dll':['Func']})
if __name__=='__main__': unittest.main()
