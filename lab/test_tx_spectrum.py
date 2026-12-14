import math
import tempfile
import unittest
import wave
import struct
from pathlib import Path
from tx_spectrum import analyze, analyze_wav, fft

class SpectrumTests(unittest.TestCase):
    def test_fft_impulse(self):
        self.assertEqual(fft([1,0,0,0]),[1,1,1,1])
    def test_two_tones(self):
        n=16384; fs=192000
        a=[.4*math.sin(2*math.pi*15000*i/fs)+.2*math.sin(2*math.pi*42000*i/fs) for i in range(n)]
        p=analyze(a,fs,count=2)['peaks']
        self.assertAlmostEqual(p[0]['frequency_hz'],15000,delta=2)
        self.assertAlmostEqual(p[1]['frequency_hz'],42000,delta=2)
        self.assertAlmostEqual(p[1]['relative_db'],-6.02,delta=1.0)
    def test_zero(self):
        self.assertEqual(analyze([0]*1024,192000)['peaks'],[])
    def test_nyquist(self):
        with self.assertRaises(ValueError): analyze([0]*1024,96000)
    def test_clipping(self):
        self.assertTrue(analyze([1]*1024,192000)['clipping_suspected'])
    def test_wav(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'capture.wav'; fs=192000; n=4096
            with wave.open(str(p),'wb') as f:
                f.setparams((2,2,fs,0,'NONE','not compressed'))
                f.writeframes(b''.join(struct.pack('<hh',0,round(10000*math.sin(2*math.pi*8000*i/fs))) for i in range(n)))
            result=analyze_wav(p,n,channel=1,count=1)
            self.assertAlmostEqual(result['peaks'][0]['frequency_hz'],8000,delta=5)
            with self.assertRaises(ValueError): analyze_wav(p,n,start=1)
    def test_invalid_length(self):
        with self.assertRaises(ValueError): analyze([0]*1000,192000)

if __name__=='__main__': unittest.main()
