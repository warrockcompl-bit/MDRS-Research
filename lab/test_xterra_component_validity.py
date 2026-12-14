import unittest
from xterra_update_capture import ComponentValidity, review, digest
from test_xterra_update_capture import descriptor, hid, put, prefix


def wire(typ, payload='', route='direct'):
    body = bytes.fromhex(f'ff{typ:02x}006f' + payload)
    return (bytes.fromhex('f411' if typ == 2 else 'f421') + body) if route == 'wrapped' else body


class ComponentValidityTests(unittest.TestCase):
    def test_solicited_status(self):
        t = ComponentValidity()
        t.observe(1, 1, wire(2))
        t.observe(2, 129, wire(0x82, '010000000700000007'))
        r = t.report()
        self.assertEqual(r['status_observations'][0]['relation'], 'single_pending_request')
        self.assertEqual(r['status_observations'][0]['missing_mask_bits'], 0)
        self.assertFalse(r['cryptographic_authorization_established'])

    def test_unpaired_transition(self):
        t = ComponentValidity()
        t.observe(1, 129, wire(0x82, '000000000100000003', 'wrapped'))
        t.observe(2, 129, wire(0x82, '010000000300000003', 'wrapped'))
        s = t.report()['status_observations']
        self.assertEqual([x['relation'] for x in s], ['unpaired', 'unpaired'])
        self.assertEqual([x['missing_mask_bits'] for x in s], [2, 0])
        self.assertEqual([x['status'] for x in s], [False, True])

    def test_overlapping_requests(self):
        t = ComponentValidity()
        for i in (1, 2): t.observe(i, 1, wire(2))
        for i in (3, 4): t.observe(i, 129, wire(0x82, '010000000700000007'))
        t.observe(5, 1, wire(2))
        t.observe(6, 129, wire(0x82, '010000000700000007'))
        self.assertEqual([o['relation'] for o in t.report()['status_observations']],
                         ['ambiguous_overlap', 'ambiguous_overlap', 'single_pending_request'])

    def test_route_separation(self):
        t = ComponentValidity()
        t.observe(1, 1, wire(2))
        t.observe(2, 129, wire(0x82, '010000000300000003', 'wrapped'))
        self.assertEqual(t.report()['unanswered_request_counts'], {'direct': 1})
        self.assertEqual(t.report()['status_observations'][0]['relation'], 'unpaired')

    def test_other_shape_not_status(self):
        t = ComponentValidity()
        t.observe(1, 129, wire(0x83, '00000003', 'wrapped'))
        t.observe(2, 129, wire(0x82, '00000003', 'wrapped'))
        self.assertEqual(t.report()['status_observations'], [])
        self.assertEqual(sum(t.report()['counts'].values()), 2)

    def test_malformed_wrapped_direction(self):
        with self.assertRaises(ValueError):
            ComponentValidity().observe(1, 129, wire(2, route='wrapped'))

    def test_integration_anchors_and_previous_output(self):
        a, b, c = b'a'*32, b'b'*32, b'c'*120
        cap = (prefix()+put('2b49',a)+put('2b4a',b)+put('2b4a',b'',offset=len(b))
               +hid(wire(0x82,'000000000100000003','wrapped'),129)
               +descriptor(0x1321)+put('2af8',c,1)+descriptor(0x1320)
               +hid(wire(2))+hid(wire(0x82,'010000000700000007'),129))
        refs = [{'id':k,'label':k,'body_sha256':digest(v),'body_bytes':len(v)} for k,v in [('TMTRGLA1',a),('TMTRGLN1',b),('TMTRCP01',c)]]
        old = review(cap,refs)
        enhanced = review(cap,refs,component_validity=True)
        v = enhanced.pop('component_validity')
        self.assertEqual(old,enhanced)
        self.assertEqual(v[0]['wrapped_transfer_anchors']['2b4a']['last_terminal_put']['offset'],len(b))
        self.assertGreater(v[0]['status_observations'][0]['packet'], v[0]['wrapped_transfer_anchors']['2b4a']['last_ack']['packet'])
        self.assertEqual(v[1]['status_observations'], [])
        self.assertEqual(v[2]['status_observations'][0]['valid_flags'],7)

if __name__ == '__main__': unittest.main()
