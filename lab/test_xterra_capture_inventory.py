import unittest
from xterra_capture_inventory import Inventory, ordinary_capture
from xterra_update_capture import review
from test_xterra_update_capture import descriptor, hid
import test_xterra_update_capture as fixtures
from test_xterra_wire_review import prefix, packet

class CaptureInventoryTests(unittest.TestCase):
    def test_counts_and_privacy(self):
        x=Inventory(); x.observe(129,b'\xff\x82\x00\x11PRIVATE')
        x.observe(1,b'\xff\x02\x00\x11')
        self.assertNotIn('PRIVATE',str(x.report()))
        self.assertEqual(x.report()['directions']['in']['logical_bytes'],11)
        self.assertEqual(x.report()['directions']['out']['max_message_bytes'],4)
    def test_unknown_no_data(self):
        x=Inventory(); x.observe(129,b'PRIVATE')
        self.assertEqual(x.report()['shapes'][0]['header'],'unclassified')
        self.assertNotIn('PRIVATE',str(x.report()))
    def test_wrapped(self):
        x=Inventory(); x.observe(129,b'\xf4\x21\xff\x83\x00\x6e\x01')
        self.assertEqual(x.report()['shapes'][0]['payload_bytes'],1)
        self.assertEqual(x.report()['shapes'][0]['route'],'wrapped')
    def test_no_traffic(self):
        r=ordinary_capture(prefix())
        self.assertEqual(r['observation'],'NO_LOGICAL_MESSAGES')
        self.assertFalse(r['detection_telemetry_established'])
    def test_inbound_without_outbound(self):
        r=ordinary_capture(prefix()+hid(b'\xff\x83\x00\x6e\x01',129))
        self.assertEqual(r['observation'],'INBOUND_WITHOUT_CAPTURED_OUTBOUND')
        self.assertEqual(r['directions']['in']['messages'],1)
    def test_foreign_payload_ignored(self):
        r=ordinary_capture(prefix()+packet(b'\xff'*64,1,1,0,dev=3))
        self.assertEqual(r['observation'],'NO_LOGICAL_MESSAGES')
    def test_multiple_phase_rejected(self):
        with self.assertRaises(ValueError):ordinary_capture(prefix()+descriptor(0x1321))
    def test_truncated_rejected(self):
        with self.assertRaises(ValueError):ordinary_capture(prefix()[:-1])
    def test_default_factory_unchanged(self):
        cap,refs=fixtures.UpdateCapture().fixture()
        before=review(cap,refs)
        after=review(cap,refs,command_inventory=True)
        stats=after.pop('command_inventory')
        self.assertEqual(before,after)
        self.assertEqual(stats[1]['directions']['in']['messages'],1)
        self.assertEqual(stats[1]['directions']['in']['max_message_bytes'],12)

if __name__=='__main__':unittest.main()
