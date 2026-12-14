import unittest
from staging_trace import ordered,origin

class StagingTest(unittest.TestCase):
    def test_order(self):
        self.assertEqual(len(ordered([(1,'a'),(2,'nop'),(3,'b')],['a','b'])),2)
    def test_wrong_order(self):
        self.assertFalse(ordered([(1,'b'),(2,'a')],['a','b']))
    def check_origin(self,seq,kind):
        rows=list(enumerate(seq+['mov DWORD PTR [esp+0x8],eax','call 0x10'],1))
        self.assertEqual(origin(rows,rows[-1][0],16)['kind'],kind)
    def test_context(self):self.check_origin(['mov eax,DWORD PTR [ebp-0x1d0]','add eax,0x8'],'context_plus_8')
    def test_object(self):self.check_origin(['mov eax,DWORD PTR [edi+0x4]','add eax,0x10'],'object_plus_16')
    def test_forward(self):self.check_origin(['mov eax,DWORD PTR [ebp+0x14]','nop'],'forwarded_stack_argument')
    def test_unrecognized(self):self.assertIsNone(origin([(1,'nop'),(2,'mov DWORD PTR [esp+0x8],eax'),(3,'call 0x10')],3,16))
    def test_wrong_target(self):self.assertIsNone(origin([(1,'add eax,0x8'),(2,'mov DWORD PTR [esp+0x8],eax'),(3,'call 0x11')],3,16))
if __name__=='__main__':unittest.main()
