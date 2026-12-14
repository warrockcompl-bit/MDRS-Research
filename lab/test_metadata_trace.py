import struct
import unittest
from metadata_trace import copy_words, metadata_prefix, callsites, match

class MetadataTraceTest(unittest.TestCase):
    def setUp(self):
        self.header=bytearray(21)
        struct.pack_into('>I',self.header,0,2)
        struct.pack_into('>I',self.header,11,1)
    def test_prefix(self): self.assertTrue(metadata_prefix(self.header))
    def test_truncated(self): self.assertFalse(metadata_prefix(self.header[:20]))
    def test_wrong_first(self):
        self.header[3]=3; self.assertFalse(metadata_prefix(self.header))
    def test_wrong_second(self):
        self.header[14]=2; self.assertFalse(metadata_prefix(self.header))
    def test_callsites(self):
        self.assertEqual(callsites([(1,'call 0x20'),(2,'jmp 0x20')],0x20),['0x1'])
    def test_match_exact(self):
        self.assertEqual(match([(1,'cmp eax,0x10'),(2,'cmp eax,0x1')],r'cmp eax,0x1'),[{'va':'0x2','instruction':'cmp eax,0x1'}])
    def test_copy_words(self):
        seq=['mov eax,DWORD PTR [esp+0x4]']
        for i in range(8):
            reg='eax' if i==7 else 'edx'; src='[eax]' if not i else f'[eax+0x{i*4:x}]'
            seq += [f'mov {reg},DWORD PTR {src}', f'mov DWORD PTR [ecx+0x{12+i*4:x}],{reg}']
        seq+=['ret 0x4']; rows=list(enumerate(seq))
        self.assertTrue(copy_words(rows)); self.assertFalse(copy_words(rows[:-1])); rows[4]=(4,'nop'); self.assertFalse(copy_words(rows))
if __name__=='__main__': unittest.main()
