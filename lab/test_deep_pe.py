import hashlib, struct, unittest
from deep_pe import PE, resources, tlv, children, authenticode_digest, signed_digest
from test_updater_pe import fixture

def resource_fixture():
    d=fixture(); struct.pack_into('<II',d,152+112,0x1000,512)
    struct.pack_into('<HHII',d,512+12,0,1,10,0x80000020)
    struct.pack_into('<HHII',d,544+12,0,1,666,0x80000040)
    struct.pack_into('<HHII',d,576+12,0,1,0,0x60)
    struct.pack_into('<IIII',d,608,0x1080,4,0,0); d[640:644]=b'test';return d
class TestDeepPE(unittest.TestCase):
    def test_resource(self):
        r=resources(PE(resource_fixture()));self.assertEqual(r[0]['path'],[10,666,0]);self.assertEqual(r[0]['sha256'],hashlib.sha256(b'test').hexdigest())
    def test_resource_cycle(self):
        d=resource_fixture();struct.pack_into('<I',d,532,0x80000000)
        with self.assertRaises(ValueError):resources(PE(d))
    def test_resource_bounds(self):
        d=resource_fixture();struct.pack_into('<I',d,612,1024)
        with self.assertRaises(ValueError):resources(PE(d))
    def test_der(self):
        self.assertEqual(children(b'\x04\x02ab\x05\x00'),[(4,b'ab'),(5,b'')])
        with self.assertRaises(ValueError):tlv(b'\x04\x03ab')
    def test_digest_exclusions(self):
        d=fixture()+bytearray(16);struct.pack_into('<II',d,152+128,1024,16)
        h=authenticode_digest(PE(d),'sha1');d[216:220]=b'abcd';d[-1]=12
        self.assertEqual(h,authenticode_digest(PE(d),'sha1'));d[700]=1;self.assertNotEqual(h,authenticode_digest(PE(d),'sha1'))
    def test_signed_digest(self):
        def seq(b):return bytes([48,len(b)])+b
        def context(b):return bytes([160,len(b)])+b
        info=seq(seq(bytes.fromhex('06052b0e03021a0500'))+b'\x04\x14'+b'X'*20)
        inner=seq(seq(b'')+info)
        content=seq(bytes.fromhex('060a2b060104018237020104')+context(inner))
        der=seq(b'\x06\x01\x2a'+context(seq(b'\x02\x01\x01\x31\x00'+content)))
        self.assertEqual(signed_digest(der),('sha1',(b'X'*20).hex()))
