import unittest
from xterra_update_capture import SettingsMigration, review, digest
from test_xterra_update_capture import descriptor, hid, put, prefix


class SettingsMigrationTests(unittest.TestCase):
    def test_observed_sequence(self):
        tracker = SettingsMigration()
        for i, (op, status) in enumerate(((2, 0), (0x42, 1), (2, 2))):
            tracker.observe(2*i+1, 1, bytes([0xff, op, 0, 0x69, 1, 69, 0]))
            tracker.observe(2*i+2, 129, bytes([0xff, 0x82, 0, 0x69, 1, 69, 0, 1, status]))
        report = tracker.report()
        self.assertEqual([x['status_byte'] for x in report['pairs']], [0, 1, 2])
        self.assertEqual([x['request_type'] for x in report['pairs']], ['02', '42', '02'])
        self.assertFalse(report['settings_values_observed'])
        self.assertFalse(report['persistence_independently_verified'])

    def test_no_observation(self):
        tracker = SettingsMigration()
        for m in ['ff020003', 'f411ff020069014500', 'ff820011'+'aa'*12]:
            tracker.observe(1, 1, bytes.fromhex(m))
        self.assertEqual(tracker.report()['pairs'], [])

    def test_unpaired_and_overlap(self):
        tracker = SettingsMigration()
        with self.assertRaises(ValueError):
            tracker.observe(1, 129, bytes.fromhex('ff8200690145000100'))
        tracker.observe(2, 1, bytes.fromhex('ff020069014500'))
        with self.assertRaises(ValueError):
            tracker.observe(3, 1, bytes.fromhex('ff020069014500'))
        with self.assertRaises(ValueError):
            tracker.report()

    def test_bad_request(self):
        for ep, data in [(129,'ff020069014500'),(1,'ff0200690145'),(1,'ff42006901450000'),(1,'ff8200690145000100')]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                SettingsMigration().observe(1, ep, bytes.fromhex(data))

    def test_bad_response(self):
        for packet, data in [(3,'ff8200690145010100'),(3,'ff8200690145000200'),(3,'ff82006901450001'),(1,'ff8200690145000100')]:
            tracker = SettingsMigration()
            tracker.observe(2, 1, bytes.fromhex('ff020069014500'))
            with self.subTest(data=data), self.assertRaises(ValueError):
                tracker.observe(packet,129,bytes.fromhex(data))

    def test_integration_scoped_and_backward_compatible(self):
        a,b,c=b'a'*32,b'b'*32,b'c'*120
        cap=(prefix()+hid(bytes.fromhex('ff020069014500'))+hid(bytes.fromhex('ff8200690145000100'),129)
             +put('2b49',a)+put('2b4a',b)+descriptor(0x1321)+put('2af8',c,1)+descriptor(0x1320))
        refs=[{'id':k,'label':k,'body_sha256':digest(v),'body_bytes':len(v)} for k,v in [('TMTRGLA1',a),('TMTRGLN1',b),('TMTRCP01',c)]]
        extended=review(cap,refs,settings_migration=True)
        phases=extended.pop('settings_migration')
        self.assertEqual(review(cap,refs),extended)
        self.assertEqual([len(x['pairs']) for x in phases],[1,0,0])
        self.assertEqual(phases[0]['pairs'][0]['target_version'],'1.69.0')

if __name__ == '__main__':
    unittest.main()
