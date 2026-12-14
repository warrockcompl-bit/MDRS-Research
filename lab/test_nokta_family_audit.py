import io, struct, unittest, zipfile
from nokta_family_audit import scan_known_envelopes, unique_member

class FamilyAudit(unittest.TestCase):
    def test_valid_header(self):
        b=struct.pack('<HII5H',0x9221,16,0,11,1,1,2,78)+bytes(12+16)
        self.assertEqual(scan_known_envelopes(b)['plausible_header_offsets'],[0])
    def test_truncated(self):
        self.assertEqual(scan_known_envelopes(b'\x21\x92')['plausible_header_offsets'],[])
    def test_oversize(self):
        b=struct.pack('<HII5H',0x9221,999,0,11,1,1,2,78)+bytes(12)
        self.assertEqual(scan_known_envelopes(b)['plausible_header_offsets'],[])
    def test_zero_size(self):
        b=struct.pack('<HII5H',0x9221,0,0,11,1,1,2,78)+bytes(12)
        self.assertEqual(scan_known_envelopes(b)['plausible_header_offsets'],[])
    def test_missing(self):
        self.assertEqual(scan_known_envelopes(bytes(64))['magic_occurrences'],0)
    def test_unique_member(self):
        with zipfile.ZipFile(io.BytesIO(),'w') as z:
            z.writestr('folder/file.exe',b'abc');self.assertEqual(unique_member(z,'file.exe'),b'abc')
    def test_ambiguous_member(self):
        with zipfile.ZipFile(io.BytesIO(),'w') as z:
            z.writestr('a/file.exe',b'a');z.writestr('b/file.exe',b'b')
            with self.assertRaises(ValueError):unique_member(z,'file.exe')
    def test_absent_member(self):
        with zipfile.ZipFile(io.BytesIO(),'w') as z:
            with self.assertRaises(ValueError):unique_member(z,'file.exe')
