import unittest
from nokta_host_audit import inf_summary,settings_summary,methods_summary
class TestHostAudit(unittest.TestCase):
    def test_inf(self):
        x=inf_summary(b'DriverVer = 06/20/2019,10.1.8.2466\n%a%=section,USB\\VID_10c4&PID_ea60\n%a%=section,USB\\VID_10c4&PID_ea60')
        self.assertEqual(x['driver_version'],'10.1.8.2466');self.assertEqual(x['candidate_usb_hardware_ids'],['USB\\VID_10C4&PID_EA60'])
    def test_comments(self):
        self.assertEqual(inf_summary(b'DriverVer=01/01/2020,1.2\n;a=x,USB\\VID_0000&PID_0000\nx=foo ;USB\\VID_0000&PID_0000')['candidate_usb_hardware_ids'],[])
    def test_utf16(self):
        self.assertEqual(inf_summary('DriverVer=01/01/2020,1.2'.encode('utf-16'))['driver_version'],'1.2')
    def test_bad_inf(self):
        with self.assertRaises(ValueError):inf_summary(b'empty')
    def test_duplicate_inf(self):
        with self.assertRaises(ValueError):inf_summary(b'DriverVer=01/01/2020,1.2\nDriverVer=01/01/2021,1.3')
    def test_config(self):
        b=b'<configuration><userSettings><DetectorUpdate.My.MySettings><setting name="FTDI_Installed"><value>False</value></setting><setting name="Silab_Installed"><value>True</value></setting></DetectorUpdate.My.MySettings></userSettings></configuration>'
        self.assertEqual(settings_summary(b),{'FTDI_Installed':False,'Silab_Installed':True})
    def test_bad_config(self):
        with self.assertRaises(ValueError):settings_summary(b'<configuration/>')
    def test_unknown_binary(self):
        with self.assertRaises(ValueError):methods_summary(b'not an updater')
