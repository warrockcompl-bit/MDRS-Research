import unittest
from variant_inventory import occurrences, inventory

class VariantInventoryTests(unittest.TestCase):
    def test_ascii(self):
        self.assertEqual(occurrences(b'xxTmTrCp02','TMTRCP02')['ascii'],[2])
    def test_utf16(self):
        self.assertEqual(occurrences(b'xx'+'X-TERRA ELITE'.encode('utf-16le'),'X-TERRA ELITE')['utf-16le'],[2])
    def test_absence(self):
        self.assertEqual(occurrences(b'other','TMTRCP02'),{'ascii':[],'utf-16le':[]})
    def test_literal(self):
        self.assertEqual(occurrences(b'a.b axb','a.b')['ascii'],[0])
    def test_separation(self):
        r=inventory(b'TMTRCP02____TMTRCP02', [{'offset':12,'bytes':8,'components':[]}])
        self.assertEqual(r['markers']['TMTRCP02']['ascii'],{'inside_packages':[12],'outside_packages':[0]})
    def test_ids_independent_of_markers(self):
        r=inventory(b'TMTRCP02', [{'offset':0,'bytes':8,'components':[{'id':'MLBBTMTRCP01'}]}])
        self.assertEqual(r['packages'][0]['component_ids'],['MLBBTMTRCP01'])
