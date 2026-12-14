import unittest
import numpy as np
from scipy.signal import firwin
from xterra_weighted_decimation import weighted_iq
from xterra_weighted_decimation_audit import replay


class WeightedTests(unittest.TestCase):
    def test_independent_weighted_qr_oracle(self):
        fs=48000;fc=5123.4;hop=100;n=9000
        rng=np.random.default_rng(146);t=np.arange(n)/fs
        c=np.cos(2*np.pi*fc*t);s=np.sin(2*np.pi*fc*t)
        a=np.rint(2**23*(.4+.025*c+.04*s+.002*rng.normal(size=n))).astype(np.int32)
        b=np.rint(2**23*(-.4+.3*c-.02*s)).astype(np.int32)
        h=np.convolve(np.convolve(np.ones(hop),np.ones(hop)),np.ones(hop));h/=h.sum()
        ends=np.arange(300,n,100);z=[]
        for e in ends:
            sl=slice(e-len(h)+1,e+1)
            X=np.stack([np.ones(len(h)),c[sl],s[sl]],axis=1)
            y=np.stack([a[sl],b[sl]],axis=1)/2**23
            fit=np.linalg.lstsq(X*np.sqrt(h[:,None]),y*np.sqrt(h[:,None]),rcond=None)[0]
            v=fit[1]+1j*fit[2];z.append(v[0]/v[1])
        tm,y=weighted_iq(a,b,fs,fc)
        expected=np.convolve(z,firwin(49,35,fs=480,window=('kaiser',5.65)))[48:len(z):4]
        np.testing.assert_allclose(y,expected,atol=2e-14,rtol=0)
        np.testing.assert_allclose(tm,(ends[48::4]-148.5-2400)/fs,atol=1e-15,rtol=0)
    def test_prefix_causal(self):
        rng=np.random.default_rng(1);n=12000;t=np.arange(n)/48000
        a=rng.integers(-50000,50000,n,dtype=np.int32);b=np.rint(2**23*.3*np.cos(2*np.pi*5000*t)).astype(np.int32)
        tm,z=weighted_iq(a,b,48000,5000)
        tm2,z2=weighted_iq(a[:8230],b[:8230],48000,5000)
        np.testing.assert_array_equal(tm2,tm[:len(tm2)]);np.testing.assert_array_equal(z2,z[:len(z2)])
    def test_constant_complex_and_dc(self):
        for fs,fc in [(48000,5123.4),(96000,14987.3)]:
            t=np.arange(fs//2)/fs;c=np.cos(2*np.pi*fc*t);s=np.sin(2*np.pi*fc*t)
            a=np.rint(2**23*(.65+.012*c-.018*s)).astype(np.int32);b=np.rint(2**23*(-.6+.2*c+.1*s)).astype(np.int32)
            tm,z=weighted_iq(a,b,fs,fc)
            np.testing.assert_allclose(z,(.012-.018j)/(.2+.1j),atol=2e-7,rtol=0)
    def test_reject(self):
        a=np.zeros(10000,dtype=np.int32)
        for x,y,fs,fc in [(a,a,48000,5000),(a,a[:-1],48000,5000),(a.astype(float),a,48000,5000),(a+8388608,a,48000,5000),(a,a,44100,5000),(a,a,48000,float('nan'))]:
            with self.subTest(fs=fs,fc=fc):
                with self.assertRaises(ValueError):weighted_iq(x,y,fs,fc)
    def test_empty_and_warmup(self):
        for n in [0,1,299,5000]:
            a=np.zeros(n,dtype=np.int32);b=np.rint(2**23*.3*np.cos(2*np.pi*5000*np.arange(n)/48000)).astype(np.int32)
            t,z=weighted_iq(a,b,48000,5000);self.assertEqual(len(t),0);self.assertEqual(len(z),0)
    def test_alias_and_passband(self):
        for fs,fc in [(48000,5000),(96000,15000),(48000,5123.4)]:
            with self.subTest(fs=fs,fc=fc):
                self.assertLess(replay(fs,fc,475,dc=.5),1e-7)
                self.assertGreater(replay(fs,fc,10,dc=.5),.0198)
    def test_shortened_stopband_tradeoff(self):
        self.assertGreater(replay(48000,5000,55,taps=33),10*replay(48000,5000,55,taps=49))

if __name__=='__main__':unittest.main()
