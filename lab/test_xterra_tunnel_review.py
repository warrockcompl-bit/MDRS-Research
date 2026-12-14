import tempfile
import unittest
from pathlib import Path
from xterra_session_review import Message
from xterra_tunnel_review import chronology, verify_tunnel


def m(packet, route, kind, selector, payload=b''):
    return Message(packet, 1 if kind=='request' else 129, b'', route, kind, selector, payload)


def trace(*, overlap=True):
    return [m(1,'wrapped','event',0x6e,b'private'),
            m(2,'control_f5','request',0x42,b'x'),
            m(3,'control_f5','request',0x44,b'y'),
            m(4,'control_f5','response',0x42,b'z'),
            *([m(5,'wrapped','request',3),m(6,'control_f5','response',0x44,b'w')]
              if overlap else [m(5,'control_f5','response',0x44,b'w'),m(6,'wrapped','request',3)]),
            m(7,'wrapped','response',3,b'abc')]


class TunnelReviewTests(unittest.TestCase):
    def test_overlap(self):
        r=chronology(trace())
        self.assertTrue(r['setup_sequence_matches_host'])
        self.assertTrue(r['setup_requests_before_first_wrapped_request'])
        self.assertFalse(r['setup_responses_before_first_wrapped_request'])
        self.assertEqual(r['wrapped_events_before_first_setup'],1)
        self.assertEqual(r['first_wrapped_request_packet'],5)

    def test_serial_response_order(self):
        r=chronology(trace(overlap=False))
        self.assertTrue(r['setup_responses_before_first_wrapped_request'])
        self.assertEqual(r['first_wrapped_request_packet'],6)

    def test_missing_setup(self):
        r=chronology([x for x in trace() if x.selector!=0x42])
        self.assertFalse(r['setup_sequence_matches_host'])
        self.assertFalse(r['setup_requests_before_first_wrapped_request'])

    def test_reversed_setup(self):
        t=trace()
        t[1]=m(2,'control_f5','request',0x44,b'y')
        t[2]=m(3,'control_f5','request',0x42,b'x')
        self.assertFalse(chronology(t)['setup_sequence_matches_host'])

    def test_no_wrapped_request(self):
        r=chronology([x for x in trace() if x.route!='wrapped'])
        self.assertTrue(r['setup_sequence_matches_host'])
        self.assertIsNone(r['first_wrapped_request_packet'])
        self.assertFalse(r['setup_requests_before_first_wrapped_request'])

    def test_empty(self):
        r=chronology([])
        self.assertEqual(r['setup_pairs'],[])
        self.assertIsNone(r['wrapped_events_before_first_setup'])
        self.assertFalse(r['setup_sequence_matches_host'])

    def test_unmatched_wrapped_request_counted(self):
        r=chronology(trace()+[m(8,'wrapped','request',4)])
        self.assertEqual(r['unresolved_frames'],1)
        self.assertEqual(r['wrapped_request_count'],2)

    def test_unmatched_setup_does_not_match_host(self):
        r=chronology(trace()+[m(8,'control_f5','request',0x42,b'x')])
        self.assertFalse(r['setup_sequence_matches_host'])
        self.assertEqual(r['unresolved_frames'],1)

    def test_privacy(self):
        self.assertNotIn('private',str(chronology(trace())))
        self.assertNotIn('abc',str(chronology(trace())))

    def test_wrong_host(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'host.exe';p.write_bytes(b'wrong')
            with self.assertRaisesRegex(ValueError,'Different host build'):
                verify_tunnel(p)
