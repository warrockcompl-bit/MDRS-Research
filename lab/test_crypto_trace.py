import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from crypto_trace import instructions, evidence, sha_iv, calls, inspect, IV, disassemble

class TraceTests(unittest.TestCase):
    def test_parser(self):
        self.assertEqual(instructions('header\n 121b845:\tcall   0xb4edd0\n 121b84a:\tmov eax,ebx'), [(0x121b845,'call 0xb4edd0'),(0x121b84a,'mov eax,ebx')])
    def test_iv_all(self):
        self.assertTrue(all(sha_iv([(i,f'mov eax,0x{v:x}') for i,v in enumerate(IV)]).values()))
    def test_iv_missing(self):
        self.assertFalse(all(sha_iv([(0,'mov eax,0x6a09e667')]).values()))
    def test_calls(self):
        self.assertEqual(calls([(0,'call eax'),(1,'call 0x1234'),(2,'jmp 0x5678')]),{0x1234})
    def test_evidence(self):
        self.assertEqual(evidence([(0x1234,'xor dl,BYTE PTR [ecx+eax*1+0xd1]')],r'^xor dl,'),[{'va':'0x1234','instruction':'xor dl,BYTE PTR [ecx+eax*1+0xd1]'}])
    def test_hash_mismatch(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'test.exe'; p.write_bytes(b'test')
            with self.assertRaisesRegex(ValueError,'SHA-256'): inspect(p,{'sha256':'wrong'})
    def test_invalid_window(self):
        with self.assertRaises(ValueError): disassemble(Path('none'),100,99)

if __name__=='__main__': unittest.main()
