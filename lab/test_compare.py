import unittest, tempfile, struct
from pathlib import Path
from compare import metrics, compare, collect

class ComparisonTests(unittest.TestCase):
    def test_identical(self):
        result=metrics(b'a'*32,b'a'*32)
        self.assertTrue(result['identical_payload']);self.assertEqual(result['aligned_16b_blocks_equal'],2)
    def test_unequal(self):
        result=metrics(b'a'*16,b'a'*16+b'b')
        self.assertFalse(result['identical_payload']);self.assertEqual(result['matching_pct'],100)
    def test_different(self):
        result=metrics(b'a'*32,b'b'*32)
        self.assertEqual(result['matching_bytes'],0);self.assertEqual(result['common_prefix_bytes'],0)
    def test_empty(self):
        with self.assertRaises(ValueError):metrics(b'',b'a')
    def test_cross_model(self):
        with tempfile.TemporaryDirectory() as d:
            paths=[]
            for model in (13,14):
                p=Path(d)/f'{model}.bin';p.write_bytes(struct.pack('<HII5H',0x9221,16,0,model,1,3,7,1)+bytes(12)+b'x'*16);paths.append(p)
            report=compare(paths);self.assertEqual(len(report['pairs']),1)
            self.assertEqual(report['pairs'][0]['metadata_b']['model_id'],14)
    def test_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.bin';p.write_bytes(b'\x21\x92')
            with self.assertRaises(ValueError):collect(p)

if __name__=='__main__': unittest.main()
