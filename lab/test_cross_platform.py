import tempfile, unittest, struct, zlib
from pathlib import Path
from analyze import minelab
from cross_platform import patch_summary, cross

class CrossTests(unittest.TestCase):
    def bundle(self, ids):
        payload=b'0123456789abcdef'; crc=zlib.crc32(payload,0xffffffff)^0xffffffff
        components=b''.join(i.encode()+struct.pack('<II',len(payload),crc)+b'test'.ljust(68,b'\0')+payload for i in ids)
        return (b'MLBF'+struct.pack('<II',len(ids),256+len(components))+b'MLBv3 Binary Packager'.ljust(64,b'\0')+struct.pack('<I',3)).ljust(256,b'\0')+components
    def test_four_components(self):
        ids=['MLBBPPS2CPM1','MLBBPPS2CPM2','MLBBPPS2GLA1','MLBBPPS2GLN1'];p=minelab(self.bundle(ids))[0]
        self.assertEqual(p['component_count'],4); self.assertEqual(p['header_field_76'],3); self.assertTrue(all(c['crc_pass'] for c in p['components']))
    def test_cross_roles(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/'a.bin',Path(d)/'b.bin';a.write_bytes(self.bundle(['MLBBTMTRCP01']));b.write_bytes(self.bundle(['MLBBPPS2CPM1','MLBBPPS2GLA1']));r=cross([a,b]);self.assertEqual(len(r['pairs']),1);self.assertTrue(r['pairs'][0]['identical_payload'])
    def test_patch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.dif';p.write_text('diff --git a/a b/a\n--- a/a\n+++ b/a\n@@ -1,2 +1,2 @@\n-x \n+x\n-y\n+z\n');r=patch_summary(p)['files'][0]; self.assertEqual(r['trailing_whitespace_equivalent'],1);self.assertEqual(r['nonmatching_added'],['z'])
