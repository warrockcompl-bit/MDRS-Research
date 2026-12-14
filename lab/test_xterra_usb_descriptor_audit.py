import unittest
from xterra_usb_descriptor_audit import audit,parse_configuration,parse_hid
from test_xterra_wire_review import packet,prefix
from test_xterra_update_capture import descriptor

CONFIG=bytes.fromhex('09022900010100c0fa0904000002030000000921110100012222000705810340000107050103400001')
REPORT=bytes.fromhex('06ffff09ffa10109ff09a71580257f75089540810209a91580257f750895409102c0')


def get(kind, data, request=0x80, length=None):
    n=len(data) if length is None else length
    setup=bytes([request,6,0,kind,0,0])+n.to_bytes(2,'little')
    return packet(setup,128,2,0,stage=0)+packet(data,128,2,1,stage=3)


class DescriptorAudit(unittest.TestCase):
    def test_config(self):
        c=parse_configuration(CONFIG); self.assertEqual(c['interface_count'],1)
        i=c['interfaces'][0]; self.assertEqual(i['class'],3); self.assertEqual(i['hid_report_length'],34)
        self.assertEqual([(e['address'],e['transfer_type'],e['max_packet_bytes']) for e in i['endpoints']],[(129,3,64),(1,3,64)])
    def test_report(self):
        r=parse_hid(REPORT); self.assertFalse(r['feature_report_declared'])
        self.assertEqual([(x['kind'],x['wire_bytes']) for x in r['reports']],[('input',64),('output',64)])
    def test_feature_and_numbered_report(self):
        r=parse_hid(bytes.fromhex('06ffff09ffa101850175089502b102c0'))
        self.assertTrue(r['feature_report_declared']); self.assertEqual(r['reports'][0]['wire_bytes'],3)
    def test_configuration_truncated(self):
        with self.assertRaises(ValueError): parse_configuration(CONFIG[:-1])
    def test_configuration_endpoint_mismatch(self):
        c=bytearray(CONFIG); c[13]=3
        with self.assertRaises(ValueError): parse_configuration(c)
    def test_configuration_bad_subdescriptor(self):
        c=bytearray(CONFIG); c[9]=0
        with self.assertRaises(ValueError): parse_configuration(c)
    def test_report_invalid(self):
        for r in (REPORT[:-1],REPORT[:-2],b'\xfe\0\0',b'\xc0',b'\xb4'):
            with self.subTest(r=r),self.assertRaises(ValueError): parse_hid(r)
    def fixture(self):
        return prefix()+get(2,CONFIG)+descriptor(0x1321)+get(2,CONFIG[:9])+get(2,CONFIG)+get(0x22,REPORT,0x81,98)+descriptor(0x1320)+get(2,CONFIG)+get(0x22,REPORT,0x81,98)
    def test_phases(self):
        r=audit(self.fixture()); self.assertEqual([x['pid'] for x in r['phases']],['1320','1321','1320'])
        self.assertEqual([x['report_descriptor_observed'] for x in r['phases']],[False,True,True])
        self.assertEqual(len({x['configuration_sha256'] for x in r['phases']}),1)
    def test_missing_config(self):
        with self.assertRaises(ValueError): audit(prefix()+descriptor(0x1321)+get(2,CONFIG)+descriptor(0x1320)+get(2,CONFIG))
    def test_conflicting_report(self):
        with self.assertRaises(ValueError): audit(self.fixture()+get(0x22,REPORT[:-1]+b'\x00',0x81))
    def test_extra_device_ignored(self):
        c=self.fixture(); self.assertEqual(audit(c)['phases'],audit(c+packet(b'private',1,1,0,dev=3))['phases'])

if __name__=='__main__': unittest.main()
