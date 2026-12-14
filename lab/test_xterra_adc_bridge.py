import csv
import math
from pathlib import Path
import tempfile
import unittest
from xterra_adc_bridge import Demodulator, replay, SCALE, MAX24, MIN24


def wave(fs,f,n,start=0,i=.21,q=-.13,dc=.08):
    return [round(SCALE*(dc+i*math.cos(math.tau*((k+start)*f%fs)/fs)+q*math.sin(math.tau*((k+start)*f%fs)/fs))) for k in range(n)]

class BridgeTests(unittest.TestCase):
    def test_all_rates_and_carriers(self):
        for fs in (48000,96000,192000):
            for f in (5000,8000,10000,15000):
                for k in (0,1,2,1111):
                    n=fs//120;start=k*n
                    with self.subTest(fs=fs,f=f,k=k):
                        r=Demodulator(fs,f,n).fit(wave(fs,f,n,start),start)
                        self.assertEqual(r['quality_ok'],1)
                        self.assertAlmostEqual(r['i'],.21,places=7)
                        self.assertAlmostEqual(r['q'],-.13,places=7)
                        self.assertAlmostEqual(r['dc'],.08,places=7)
                        self.assertLess(r['residual_rms'],1/SCALE)
    def test_dc_only(self):
        r=Demodulator(48000,5000,400).fit([10000]*400,400)
        self.assertAlmostEqual(r['i'],0);self.assertAlmostEqual(r['q'],0)
    def test_rail_hits(self):
        d=Demodulator(48000,5000,400)
        x=[0]*400;x[3]=MAX24;x[4]=MIN24
        r=d.fit(x,0);self.assertEqual(r['rail_hits'],2);self.assertEqual(r['quality_ok'],0);self.assertIsNone(r['i'])
    def test_invalid_samples(self):
        d=Demodulator(48000,5000,400)
        for x in ([0]*399,[MAX24+1]*400,[float('nan')]*400):
            with self.assertRaises(ValueError):d.fit(x,0)
        with self.assertRaises(ValueError):d.fit([0]*400,-1)
    def test_invalid_config(self):
        for p in [(48000,24000,400),(48000,5000,8),(192001,5000,400),(0,5000,400),(48000,0,400),(48000,5000,65537)]:
            with self.subTest(p=p),self.assertRaises(ValueError):Demodulator(*p)
    def test_stereo_and_tail(self):
        with tempfile.TemporaryDirectory() as t:
            src,dst=Path(t)/'x.raw',Path(t)/'out.csv'
            a=wave(48000,5000,805)
            a[405]=MIN24
            src.write_bytes(b''.join((0).to_bytes(3,'little',signed=True)+x.to_bytes(3,'little',signed=True) for x in a))
            report=replay(src,dst,48000,5000,400,2,1)
            self.assertEqual((report['blocks'],report['invalid_blocks'],report['discarded_tail_frames']),(2,1,5))
            with dst.open() as f: rows=list(csv.DictReader(f))
            self.assertAlmostEqual(float(rows[0]['i']),.21,places=7)
            self.assertEqual(rows[1]['i'],'');self.assertEqual(rows[1]['sequence'],'1')
            self.assertFalse(report['calibration_validated'])
            self.assertEqual(report['output_rate_hz'],120)
            old=dst.read_bytes()
            with self.assertRaises(ValueError):replay(src,dst,48000,5000,400,2,1)
            self.assertEqual(dst.read_bytes(),old)
    def test_bad_frame(self):
        with tempfile.TemporaryDirectory() as t:
            src,dst=Path(t)/'x.raw',Path(t)/'out.csv';src.write_bytes(b'0'*1201)
            with self.assertRaises(ValueError):replay(src,dst,48000,5000,400,1,0)
            self.assertFalse(dst.exists())
    def test_no_full_block(self):
        with tempfile.TemporaryDirectory() as t:
            src,dst=Path(t)/'x.raw',Path(t)/'out.csv';src.write_bytes(b'\0'*1197)
            with self.assertRaises(ValueError):replay(src,dst,48000,5000,400,1,0)
            self.assertFalse(dst.exists())
    def test_bad_channel(self):
        with self.assertRaises(ValueError):replay('a','b',48000,5000,400,2,2)
    def test_independent_future(self):
        d=Demodulator(48000,5000,400)
        x=wave(48000,5000,800);a=d.fit(x[:400],0)
        x[400:]=[MIN24]*400
        self.assertEqual(a,d.fit(x[:400],0))

if __name__=='__main__':unittest.main()
