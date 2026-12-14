import unittest
from xterra_session_review import classify, correlate, OfflineTranscript, read_session, summarize
from test_xterra_wire_review import prefix, packet, framed
from xterra_wire_review import review


def frame(ep, body, pos=1):
    return classify(pos,ep,bytes([len(body)-1])+body+b'\0\0')


def report(ep, body):
    return packet((framed(bytes([len(body)-1])+body)+b'\0').ljust(64,b'\0'),ep,1,ep>>7)


class SessionTests(unittest.TestCase):
    def test_direct_and_wrapped_distinct(self):
        a=frame(1,b'\xff\x02\0\x03')
        b=frame(1,b'\xf4\x11\xff\x02\0\x03')
        self.assertNotEqual(a.key,b.key)
        self.assertEqual((a.kind,b.kind),('request','request'))

    def test_interleaving_and_event(self):
        a=frame(1,b'\xff\x02\0\x03')
        b=frame(1,b'\xf4\x11\xff\x02\0\x03')
        e=frame(129,b'\xf4\x21\xff\x83\0\x03x')
        c=frame(129,b'\xf4\x21\xff\x82\0\x03abcde')
        d=frame(129,b'\xff\x82\0\x03abcde')
        self.assertEqual(correlate([a,b,e,c,d]), ([(b,c),(a,d)],[e],[]))

    def test_duplicate_pending_ambiguous(self):
        a=frame(1,b'\xff\x02\0\x03')
        b=frame(129,b'\xff\x82\0\x03abcde')
        self.assertEqual(correlate([a,a,b]),([],[],[a,a,b]))

    def test_response_before_request(self):
        a=frame(1,b'\xff\x02\0\x03')
        b=frame(129,b'\xff\x82\0\x03abcde')
        self.assertEqual(correlate([b,a]),([],[],[b,a]))

    def test_wrong_direction(self):
        a=frame(1,b'\xf4\x21\xff\x02\0\x03')
        self.assertEqual(a.kind,'unknown')

    def test_control_pairs(self):
        a=frame(1,b'\xf5\x42\x01\xa2')
        b=frame(129,b'\xf5\x82\x01\xf7')
        self.assertEqual(correlate([a,b]), ([(a,b)],[],[]))

    def test_replay_order_and_rejection(self):
        e=frame(129,b'\xf4\x21\xff\x83\0\x03x')
        a=frame(1,b'\xff\x02\0\x03')
        b=frame(129,b'\xff\x82\0\x03abcde')
        r=OfflineTranscript([e,a,b,e])
        with self.assertRaises(ValueError):r.exchange(a.raw)
        self.assertEqual(r.drain(),(e.raw,))
        with self.assertRaises(ValueError):r.exchange(b'wrong')
        self.assertEqual(r.exchange(a.raw),(b.raw,e.raw))
        self.assertTrue(r.complete)
        with self.assertRaises(ValueError):r.exchange(a.raw)

    def test_callback_after_validation(self):
        cap=prefix()+report(1,b'\xff\x02\0\x03')
        got=[]
        with self.assertRaises(ValueError):review(cap+b'bad',frame_sink=lambda *args:got.append(args))
        self.assertEqual(got,[])
        review(cap,frame_sink=lambda *args:got.append(args))
        self.assertEqual(len(got),1)

    def test_summary_version_candidate_and_privacy(self):
        cap=prefix()+report(1,b'\xff\x02\0\x03')+report(129,b'\xff\x82\0\x03\x01\x4f\0xy')
        cap+=report(1,b'\xf4\x11\xff\x02\0\x03')+report(129,b'\xf4\x21\xff\x82\0\x03\x03\x03\x04xy')
        s=summarize(cap)
        self.assertEqual(s['version_candidate'],'1.79.0-3.3.4')
        self.assertEqual(s['matched_pairs'],2)
        self.assertTrue(s['offline_replay_exact'])
        self.assertFalse(s['raw_payload_exported'])
        self.assertNotIn('xy',str(s))

    def test_partial_version_not_exported(self):
        cap=prefix()+report(1,b'\xff\x02\0\x03')+report(129,b'\xff\x82\0\x03\x01\x4f\0xy')
        self.assertIsNone(summarize(cap)['version_candidate'])

    def test_exact_capture_summary_backward_compatible(self):
        cap=prefix()+report(1,b'\xff\x02\0\x03')
        self.assertEqual(read_session(cap)[0],review(cap))

if __name__=='__main__':unittest.main()
