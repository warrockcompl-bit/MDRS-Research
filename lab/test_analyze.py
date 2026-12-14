import unittest, struct, zlib
from analyze import nokta, minelab
class Tests(unittest.TestCase):
    def test_nokta(self):
        data=struct.pack('<HII5H',0x9221,4,0,13,1,3,7,1)+bytes(12)+b'abcd'
        self.assertEqual(nokta(data)[0]['model'],'Simplex Ultra')
        with self.assertRaises(ValueError): nokta(data[:-1])
        with self.assertRaises(ValueError): nokta(b'\0'+data[1:])
    def test_minelab(self):
        payload=b'123456789'; crc=zlib.crc32(payload,0xffffffff)^0xffffffff
        self.assertEqual(crc,0x2dfd2d88)
        component=b'MLBBTMTRCP01'+struct.pack('<II',len(payload),crc)+b'test'.ljust(68,b'\0')+payload
        header=(b'MLBF'+struct.pack('<II',1,256+len(component))+b'MLBv3 Binary Packager'.ljust(64,b'\0')+struct.pack('<I',3)).ljust(256,b'\0')
        self.assertTrue(minelab(header+component)[0]['components'][0]['crc_pass'])
        self.assertFalse(minelab(header+component[:-1]+b'x')[0]['components'][0]['crc_pass'])
        with self.assertRaises(ValueError): minelab(header+component[:-1])
if __name__=='__main__': unittest.main()
