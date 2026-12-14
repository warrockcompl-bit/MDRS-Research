import struct
import unittest
from pathlib import Path
from xterra_ordinary_probe import passive_probe,parse_windows
from test_xterra_wire_review import prefix,packet
from test_xterra_update_capture import hid

# Fixtures use actual pcapng EPB structure with deterministic epoch timestamps.
BASE=1700000000000

def stamp(raw, ms):
    b=bytearray(raw);pos=0
    while pos<len(b):
        kind,n=struct.unpack_from('<II',b,pos)
        if kind==6:
            t=(BASE+ms)*1000
            struct.pack_into('<II',b,pos+12,t>>32,t&0xffffffff)
        pos+=n
    return bytes(b)

def m(screen='detect'):
    return {'schema':1,'screen':screen,'baseline':[BASE+1000,BASE+3000],'stimulus':[BASE+4000,BASE+6000]}

def fixture(*rows):
    return stamp(prefix(),0)+b''.join(stamp(p,t) for t,p in rows)+stamp(packet(b'OTHER',1,1,0,dev=3),7000)

class Probe(unittest.TestCase):
    def test_silence_no_poll(self):
        r=passive_probe(fixture(),m());self.assertEqual(r['windows']['baseline']['observation'],'NO_OBSERVED_READ_SUBMISSIONS_OR_SUCCESS');self.assertFalse(r['detection_telemetry_established'])
    def test_poll_without_completion(self):
        r=passive_probe(fixture((1500,packet(b'',129,1,0))),m());self.assertEqual(r['windows']['baseline']['observation'],'READ_SUBMISSIONS_WITHOUT_OBSERVED_SUCCESS')
    def test_zero_report(self):
        r=passive_probe(fixture((4500,packet(b'\0'*64,129,1,1))),m());self.assertEqual(r['windows']['stimulus']['observation'],'READ_COMPLETIONS_WITHOUT_LOGICAL_MESSAGES');self.assertEqual(r['windows']['stimulus']['transport']['in_zero_only_reports'],1)
    def test_message_and_privacy(self):
        r=passive_probe(fixture((2000,hid(b'\xff\x83\x00\x6ePRIVATE',129))),m());self.assertEqual(r['windows']['baseline']['logical']['directions']['in']['messages'],1);self.assertNotIn('PRIVATE',str(r));self.assertFalse(r['detection_telemetry_established'])
    def test_error_completion(self):
        r=passive_probe(fixture((2000,packet(b'',129,1,0)),(2100,packet(b'',129,1,1,status=1))),m());self.assertEqual(r['windows']['baseline']['transport']['in_error_packets'],1)
    def test_foreign_payload_ignored(self):
        r=passive_probe(fixture((4500,packet(b'\xff'*64,129,1,1,dev=3))),m());self.assertEqual(r['windows']['stimulus']['transport']['in_payload_reports'],0)
    def test_incomplete_coverage(self):
        r=passive_probe(stamp(prefix(),0),m());self.assertFalse(r['windows']['stimulus']['capture_coverage_established']);self.assertEqual(r['windows']['baseline']['observation'],'CAPTURE_COVERAGE_NOT_ESTABLISHED')
    def test_reversed_timestamps(self):
        with self.assertRaisesRegex(ValueError,'Non-monotonic'):passive_probe(fixture((4500,packet(b'',129,1,0)),(2000,packet(b'',129,1,0))),m())
    def test_small_same_window_jitter(self):
        r=passive_probe(fixture((2001,packet(b'',129,1,0)),(2000,packet(b'',129,1,0))),m());self.assertEqual(r['capture_order_reversals'],1);self.assertEqual(r['max_reversal_us'],1000)
    def test_invalid_markers(self):
        for changes in [{'schema':True},{'screen':'working'},{'baseline':[BASE+5000,BASE+7000]},{'stimulus':[True,BASE+6000]}]:
            with self.subTest(changes=changes),self.assertRaises(ValueError):parse_windows(dict(m(),**changes))
    def test_pc_mode_retained(self):
        self.assertEqual(passive_probe(fixture(),m('pc'))['screen_observation'],'pc')
    def test_all_screens_ineligible_for_target_inference(self):
        expected={'pc':'NOT_APPLICABLE_PC_MODE','other':'NOT_APPLICABLE_UNVERIFIED_MODE',
                  'unknown':'NOT_APPLICABLE_UNVERIFIED_MODE','detect':'UNVERIFIED_DETECTION_WHILE_USB_CONNECTED'}
        for screen,status in expected.items():
            with self.subTest(screen=screen):
                r=passive_probe(fixture((2000,hid(b'\xff\x83\x00\x6ePRIVATE',129))),m(screen))
                self.assertEqual(r['detection_comparison_status'],status)
                self.assertFalse(r['detection_comparison_eligible'])
                self.assertFalse(r['detection_telemetry_established'])
                self.assertEqual(r['windows']['baseline']['logical']['directions']['in']['messages'],1)
    def test_retired_launchers_do_not_invoke_capture(self):
        root=Path(__file__).parent
        for name in ('START_XTERRA_ORDINARY_PROBE.cmd','xterra_ordinary_probe.ps1'):
            with self.subTest(name=name):
                content=(root/name).read_text().lower()
                self.assertIn('not_applicable',content)
                for token in ('start-process','tshark','usbpcap','read-host','powershell.exe','start-sleep','-w '):
                    self.assertNotIn(token,content)
    def test_boundary_message_excluded(self):
        data=hid(b'\xff\x83\x00\x6e'+b'Z'*100,129)
        first_size=struct.unpack_from('<I',data,4)[0]
        r=passive_probe(fixture((2900,data[:first_size]),(4100,data[first_size:])),m());self.assertEqual(r['cross_window_messages_excluded'],1);self.assertEqual(r['windows']['stimulus']['logical']['directions']['in']['messages'],0)

if __name__=='__main__':unittest.main()
