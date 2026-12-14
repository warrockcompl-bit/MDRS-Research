import unittest
from xterra_update_capture import PhaseIdentity, review, digest
from test_xterra_update_capture import descriptor, hid, put, prefix


class PhaseIdentityTests(unittest.TestCase):
    def test_interleaved_and_repeated_pairs(self):
        t = PhaseIdentity()
        for _ in range(2):
            t.observe(1, bytes.fromhex('ff020014'))
            t.observe(1, bytes.fromhex('ff020023'))
            t.observe(129, bytes.fromhex('ff82002303'))
            t.observe(129, bytes.fromhex('ff820014009100030003'))
        self.assertEqual(t.report(), {'hardware': {'value': 3, 'pairs': 2},
                         'product_tuple': {'value': [145, 3, 3], 'pairs': 2}})

    def test_version_suffix(self):
        t = PhaseIdentity()
        t.observe(1, bytes.fromhex('ff020003'))
        t.observe(129, bytes.fromhex('ff820003014f0002de'))
        self.assertEqual(t.report()['version'], {'value': '1.79.0+734', 'pairs': 1})

    def test_unpaired(self):
        with self.assertRaises(ValueError):
            PhaseIdentity().observe(129, bytes.fromhex('ff82002303'))

    def test_pending_and_duplicate(self):
        t = PhaseIdentity()
        t.observe(1, bytes.fromhex('ff020023'))
        with self.assertRaises(ValueError): t.report()
        with self.assertRaises(ValueError): t.observe(1, bytes.fromhex('ff020023'))

    def test_malformed_direction_and_length(self):
        for ep, data in [(129, 'ff020023'), (1, 'ff82002303'), (1, 'ff02002300')]:
            with self.subTest(ep=ep, data=data), self.assertRaises(ValueError):
                PhaseIdentity().observe(ep, bytes.fromhex(data))
        t = PhaseIdentity()
        t.observe(1, bytes.fromhex('ff020023'))
        with self.assertRaises(ValueError): t.observe(129, bytes.fromhex('ff8200230300'))

    def test_conflicting_repeated_identity(self):
        t = PhaseIdentity()
        for value in (3, 4):
            t.observe(1, bytes.fromhex('ff020023'))
            t.observe(129, bytes.fromhex('ff820023') + bytes([value]))
        with self.assertRaises(ValueError): t.report()

    def test_private_and_wrapped_ignored(self):
        t = PhaseIdentity()
        for data in ('ff820011' + '99' * 16, 'ff82003811223344', 'f421ff82002301'):
            t.observe(129, bytes.fromhex(data))
        self.assertEqual(t.report(), {})

    def test_integration_scoped_and_backward_compatible(self):
        a, b, c = b'a'*32, b'b'*32, b'c'*120
        def pair(req, resp): return hid(bytes.fromhex(req))+hid(bytes.fromhex(resp),129)
        cap = (prefix()+pair('ff020014','ff8200140090004a004a')+put('2b49',a)+put('2b4a',b)
               +descriptor(0x1321)+pair('ff020014','ff820014009100030003')+put('2af8',c,1)
               +descriptor(0x1320)+pair('ff020014','ff820014009000460046'))
        refs = [{'id':k,'label':k,'body_sha256':digest(v),'body_bytes':len(v)} for k,v in [('TMTRGLA1',a),('TMTRGLN1',b),('TMTRCP01',c)]]
        original = review(cap, refs)
        enhanced = review(cap, refs, phase_identity=True)
        phases = enhanced.pop('phase_identity')
        self.assertEqual(original, enhanced)
        self.assertEqual([p['fields']['product_tuple']['value'] for p in phases], [[144,74,74],[145,3,3],[144,70,70]])
        self.assertEqual([p['pid'] for p in phases], ['1320','1321','1320'])
        self.assertNotIn('model', phases[1]['fields'])


if __name__ == '__main__': unittest.main()
