import csv
import math
from pathlib import Path
import tempfile
import unittest
from xterra_adc_bridge import SCALE, MAX24
from xterra_adc_reference import ReferenceDemodulator, replay


def wave(fs,f,n,start=0,i=.21,q=-.13,dc=.08,delay=0):
    return [round(SCALE*(dc+i*math.cos(math.tau*f*(k+start-delay)/fs)+q*math.sin(math.tau*f*(k+start-delay)/fs))) for k in range(n)]


class ReferenceTests(unittest.TestCase):
    def test_nominal_all_rates_carriers(self):
        for fs in (48000,96000,192000):
            for f in (5000,8000,10000,15000):
                n=fs//120;d=ReferenceDemodulator(fs,f,n,.05,.1)
                for start in (0,1111*n):
                    with self.subTest(fs=fs,f=f,start=start):
                        s=wave(fs,f,n,start);r=wave(fs,f,n,start,i=.3,q=.2)
                        out=d.fit(s,r,start);expected=complex(.21,-.13)/complex(.3,.2)
                        self.assertEqual(out['quality_ok'],1)
                        self.assertAlmostEqual(out['i'],expected.real,places=6)
                        self.assertAlmostEqual(out['q'],expected.imag,places=6)
    def test_common_drift(self):
        d=ReferenceDemodulator(48000,5000,400,.05,.1)
        for drift in (-1,1):
            for start in (0,12000,24000,48000):
                s=wave(48000,5000+drift,400,start);r=wave(48000,5000+drift,400,start,i=.3,q=.2)
                a=d.fit(s,r,start);z=complex(a['i'],a['q'])
                self.assertLess(abs(z-complex(.21,-.13)/complex(.3,.2)),.001)
    def test_common_gain(self):
        d=ReferenceDemodulator(48000,5000,400,.05,.1)
        for gain in (.5,1,1.5):
            a=d.fit(wave(48000,5000,400,i=.21*gain,q=-.13*gain),wave(48000,5000,400,i=.3*gain,q=.2*gain),0)
            self.assertAlmostEqual(a['i'],(complex(.21,-.13)/complex(.3,.2)).real,places=6)
    def test_rail_either_channel(self):
        d=ReferenceDemodulator(48000,5000,400,.05,.1);r=wave(48000,5000,400);bad=r.copy();bad[0]=MAX24
        for x,y in [(bad,r),(r,bad)]:
            a=d.fit(x,y,0);self.assertEqual(a['reason'],'rail_hit');self.assertIsNone(a['i'])
    def test_weak_reference(self):
        d=ReferenceDemodulator(48000,5000,400,.05,.1)
        a=d.fit(wave(48000,5000,400),[0]*400,0)
        self.assertEqual(a['reason'],'weak_reference');self.assertIsNone(a['i'])
    def test_bad_residual(self):
        d=ReferenceDemodulator(48000,5000,400,.05,.1)
        a=d.fit(wave(48000,5000,400),wave(48000,7000,400,i=.3,q=.2),0)
        self.assertNotEqual(a['reason'],'ok')
        r=[x+y for x,y in zip(wave(48000,5000,400,i=.3,q=.2,dc=0),wave(48000,7000,400,i=.2,q=0,dc=0))]
        self.assertEqual(d.fit(wave(48000,5000,400),r,0)['reason'],'reference_residual')
    def test_zero_signal(self):
        a=ReferenceDemodulator(48000,5000,400,.05,.1).fit([0]*400,wave(48000,5000,400),0)
        self.assertEqual(a['amplitude'],0);self.assertIsNone(a['phase_deg'])
    def test_invalid_configuration(self):
        for a,b in [(0,.1),(.1,0),(float('nan'),.1),(.1,float('inf')),(2,.1)]:
            with self.assertRaises(ValueError):ReferenceDemodulator(48000,5000,400,a,b)
    def test_replay(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);s=p/'in.raw';o=p/'out.csv';x=wave(48000,5000,805);y=wave(48000,5000,805,i=.3,q=.2);y[401]=MAX24
            s.write_bytes(b''.join(a.to_bytes(3,'little',signed=True)+b.to_bytes(3,'little',signed=True) for a,b in zip(x,y)))
            report=replay(s,o,48000,5000,400,0,.05,.1)
            self.assertEqual((report['blocks'],report['invalid_blocks'],report['discarded_tail_frames']),(2,1,5));self.assertFalse(report['device_compatible'])
            with o.open() as f: rows=list(csv.DictReader(f))
            self.assertEqual(rows[1]['reason'],'rail_hit');self.assertEqual(rows[1]['i'],'')
            original=o.read_bytes()
            with self.assertRaises(ValueError):replay(s,o,48000,5000,400,0,.05,.1)
            self.assertEqual(o.read_bytes(),original)
    def test_replay_bad_frame(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);s=p/'in.raw';o=p/'out.csv';s.write_bytes(bytes(2401))
            with self.assertRaises(ValueError):replay(s,o,48000,5000,400,0,.05,.1)
            self.assertFalse(o.exists())
    def test_channel_skew_not_corrected(self):
        d=ReferenceDemodulator(48000,5000,400,.05,.1)
        a=d.fit(wave(48000,5000,400,i=.2,q=0,delay=1),wave(48000,5000,400,i=.3,q=0),0)
        self.assertAlmostEqual(a['phase_deg'],37.5,places=4)

if __name__=='__main__':unittest.main()
