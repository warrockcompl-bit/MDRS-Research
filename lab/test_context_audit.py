import unittest
from context_audit import context_checks

class ContextTests(unittest.TestCase):
    def sample(self):
        return [(0x100,'mov DWORD PTR [ebp-0x1d0],ecx'),(0x110,'mov edi,DWORD PTR [ebp-0x1d0]'),(0x114,'cmp eax,DWORD PTR [edi]'),(0x116,'je 0x120'),(0x120,'mov eax,DWORD PTR [edi+0x4]'),(0x123,'cmp edx,eax'),(0x125,'jne 0x118'),(0x130,'mov eax,DWORD PTR [eax+0x24]'),(0x133,'call eax'),(0x135,'mov esi,DWORD PTR [ebp-0x188]'),(0x138,'test esi,esi'),(0x13a,'je 0x180'),(0x140,'mov eax,DWORD PTR [ebp-0x1d0]'),(0x145,'add eax,0x8'),(0x148,'mov DWORD PTR [esp+0x8],eax'),(0x150,'call 0x500')]
    def test_match(self): self.assertTrue(context_checks(self.sample(),0x500,0)['pass'])
    def test_missing_high_word(self): self.assertFalse(context_checks([x for x in self.sample() if x[0]!=0x123],0x500,0)['pass'])
    def test_missing_callback(self): self.assertFalse(context_checks([x for x in self.sample() if x[0]!=0x133],0x500,0)['pass'])
    def test_missing_gate(self): self.assertFalse(context_checks([x for x in self.sample() if x[0]!=0x138],0x500,0)['pass'])
    def test_wrong_target(self): self.assertFalse(context_checks(self.sample(),0x501,0)['pass'])
    def test_missing_context(self): self.assertFalse(context_checks([x for x in self.sample() if x[0]!=0x100],0x500,0)['pass'])
