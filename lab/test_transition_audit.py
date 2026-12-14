import unittest
from transition_audit import assignments,setter_evidence
class Tests(unittest.TestCase):
    def test_assignment(self):
        r=assignments([(1,'mov DWORD PTR [esp],0x7'),(2,'mov ecx,eax'),(3,'call 0x100')],256)
        self.assertEqual([(x['state'],x['name']) for x in r],[(7,'EXTRACTING_FIRMWARE')])
    def test_intervening_call(self):
        self.assertEqual(assignments([(1,'mov DWORD PTR [esp],0x7'),(2,'call 0x200'),(3,'call 0x100')],256),[])
    def test_branch(self):
        self.assertEqual(assignments([(1,'mov DWORD PTR [esp],0x7'),(2,'je 0x200'),(3,'call 0x100')],256),[])
    def test_invalid_state(self):
        self.assertEqual(assignments([(1,'mov DWORD PTR [esp],0xc'),(2,'call 0x100')],256),[])
    def test_setter(self):
        rows=list(enumerate(('mov eax,DWORD PTR [ecx+0x18]','cmp eax,DWORD PTR [ebp+0x8]','mov edx,DWORD PTR [ebp+0x8]','mov DWORD PTR [eax+0x18],edx')))
        self.assertEqual(len(setter_evidence(rows)),4)
        self.assertEqual(setter_evidence(rows[:-1]),[])
