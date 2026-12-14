import unittest
from radio_evidence import marker_offsets, compare_capacity

class RadioEvidenceTests(unittest.TestCase):
    def test_offsets(self):
        self.assertEqual(marker_offsets(b'xxCPUAPPcpuapp', b'CPUAPP'), [2, 8])
    def test_missing(self):
        self.assertEqual(marker_offsets(b'abc', b'nRF5340'), [])
    def test_literal(self):
        self.assertEqual(marker_offsets(b'a.b axb', b'a.b'), [0])
    def test_app(self):
        self.assertEqual(compare_capacity({'id':'MLBBTMTRGLA1','payload':{'bytes':967904}})['packaged_minus_capacity_bytes'], -80672)
    def test_net(self):
        self.assertEqual(compare_capacity({'id':'MLBBTMTRGLN1','payload':{'bytes':263360}})['packaged_minus_capacity_bytes'], 1216)
    def test_main(self):
        self.assertIsNone(compare_capacity({'id':'MLBBTMTRCP01','payload':{'bytes':787616}}))
