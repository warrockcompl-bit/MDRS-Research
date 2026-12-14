import unittest
from xterra_update_capture import review_control_events, review, digest
from test_xterra_update_capture import descriptor, hid, put, prefix


def event(packet,kind,offset,length):
    return dict(packet=packet,kind=kind,offset=offset,length=length)


def sequence():
    return [event(1,'put',0,4),event(2,'ack',4,0),event(3,'put',4,0),event(4,'ack',4,0)]


class ControlTimeline(unittest.TestCase):
    def test_pairs_and_terminal(self):
        r=review_control_events(sequence(),10)
        self.assertEqual((r['data_pairs'],r['terminal_pairs'],r['bytes']),(1,1,4))
        self.assertFalse(r['explicit_final_acceptance_response_established'])
    def test_bad_order(self):
        rows=sequence(); rows[0],rows[1]=rows[1],rows[0]
        with self.assertRaises(ValueError): review_control_events(rows,10)
    def test_bad_offset(self):
        rows=sequence(); rows[1]['offset']=3
        with self.assertRaises(ValueError): review_control_events(rows,10)
    def test_missing_terminal(self):
        with self.assertRaises(ValueError): review_control_events(sequence()[:2],10)
    def test_missing_ack(self):
        with self.assertRaises(ValueError): review_control_events(sequence()[:-1],10)
    def test_transfer_after_terminal(self):
        with self.assertRaises(ValueError): review_control_events(sequence()+[event(5,'put',4,1),event(6,'ack',5,0)],10)
    def test_integration(self):
        a,b,c=b'a'*32,b'b'*32,b'c'*120
        cap=(prefix()+put('2b49',a)+put('2b4a',b)+descriptor(0x1321)
             +hid(bytes.fromhex('ff8200030417040051'),129)+put('2af8',c,1)
             +put('2af8',b'',1,len(c))+hid(bytes.fromhex('ff420005'))+descriptor(0x1320))
        refs=[{'id':k,'label':k,'body_sha256':digest(v),'body_bytes':len(v)} for k,v in [('TMTRGLA1',a),('TMTRGLN1',b),('TMTRCP01',c)]]
        original=review(cap,refs)
        enhanced=review(cap,refs,control_timeline=True)
        timeline=enhanced.pop('control_timeline')
        self.assertEqual(original,enhanced)
        self.assertEqual(timeline['boot_version_fields'],['4.23.4+81'])
        self.assertTrue(timeline['final_control_request_observed'])
        self.assertEqual(timeline['bytes'],120)

if __name__=='__main__': unittest.main()
