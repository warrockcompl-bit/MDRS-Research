import io, struct, tempfile, unittest, zipfile, warnings
from pathlib import Path
from unittest.mock import patch
from package_inventory import classify, inventory, compare


def make_zip(entries):
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w') as z:
        for name,b in entries: z.writestr(name,b)
    return out.getvalue()

class Tests(unittest.TestCase):
    def scan(self,entries):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'x.zip';p.write_bytes(make_zip(entries));return inventory(p)
    def test_unknown_bin(self):
        r=self.scan([('foo.bin',b'random')]);self.assertEqual(r['entries'][0]['kind'],'unknown')
    def test_known(self):
        data=struct.pack('<HII5H',0x9221,4,0,13,1,3,7,1)+bytes(12)+b'abcd'
        r=self.scan([('arbitrary.dat',data)]);self.assertEqual(r['entries'][0]['records'][0]['model_id'],13)
    def test_invalid_candidate(self):
        self.assertIn('parse_error',self.scan([('x',b'\x21\x92')])['entries'][0])
    def test_nested(self):
        r=self.scan([('nested',make_zip([('a',b'hello')]))]);self.assertEqual(r['entries'][1]['path'],['nested','a'])
    def test_depth(self):
        with patch('package_inventory.MAX_DEPTH',0):
            r=self.scan([('nested',make_zip([('a',b'hello')]))]);self.assertFalse(r['zip_scan_complete_within_scope'])
    def test_duplicate(self):
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            with self.assertRaisesRegex(ValueError,'duplicate'):self.scan([('a',b'x'),('a',b'y')])
    def test_size(self):
        with patch('package_inventory.MAX_TOTAL',3):
            with self.assertRaisesRegex(ValueError,'size'):self.scan([('a',b'1234')])
    def test_count(self):
        with patch('package_inventory.MAX_ENTRIES',1):
            with self.assertRaisesRegex(ValueError,'count'):self.scan([('a',b'x'),('b',b'y')])
    def test_compare(self):
        a=self.scan([('one',b'abc')]);b=self.scan([('two',b'abc'),('three',b'x')]);r=compare(a,b)
        self.assertEqual(len(r['identical_member_hashes']),1);self.assertEqual(r['unique_hashes_b'],1)
    def test_pe(self):
        data=bytearray(128);data[:2]=b'MZ';struct.pack_into('<I',data,60,64);data[64:68]=b'PE\0\0';struct.pack_into('<H',data,68,0x8664)
        self.assertEqual(classify(bytes(data)),('PE','x64'))
    def test_macho(self):self.assertEqual(classify(b'\xcf\xfa\xed\xfe')[0],'Mach-O or universal candidate')
    def test_no_extract(self):
        r=self.scan([('../outside',b'abc')]);self.assertEqual(r['entries'][0]['path'],['../outside'])
    def test_appledouble(self):self.assertEqual(classify(bytes.fromhex('0005160700020000'))[0],'AppleDouble/AppleSingle metadata candidate')
    def test_crc(self):
        raw=make_zip([('a',b'unique-test-data')]);idx=raw.index(b'unique-test-data');raw=raw[:idx]+b'X'+raw[idx+1:]
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'bad.zip';p.write_bytes(raw)
            with self.assertRaises(zipfile.BadZipFile):inventory(p)
