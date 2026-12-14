import unittest
from nokta_identity import candidates, audit

class IdentityTests(unittest.TestCase):
    def test_read(self):
        self.assertEqual(candidates(bytes.fromhex('007b5f0000042a'),95),[{'offset':1,'operation':'read'}])
    def test_write(self):
        self.assertEqual(candidates(bytes.fromhex('7d5f000004'),95),[{'offset':0,'operation':'write'}])
    def test_address(self):
        self.assertEqual(candidates(bytes.fromhex('7c5f000004'),95),[{'offset':0,'operation':'address'}])
    def test_wrong_token(self):
        self.assertEqual(candidates(bytes.fromhex('7b60000004'),95),[])
    def test_truncated(self):
        self.assertEqual(candidates(bytes.fromhex('7b5f0000'),95),[])
    def test_empty(self):
        self.assertEqual(candidates(b'',95),[])
    def test_unknown_updater(self):
        with self.assertRaises(ValueError): audit(b'not the updater')
