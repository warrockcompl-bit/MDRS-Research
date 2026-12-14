import math
import struct
import subprocess
import sys
import json
import tempfile
import unittest
import wave
from pathlib import Path
from tx_baseline import compare


class BaselineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def wav(self, name, tones=(), *, rate=192000, frames=8192, clipped=False, channels=1):
        p = self.root / name
        with wave.open(str(p), 'wb') as f:
            f.setparams((channels, 2, rate, 0, 'NONE', ''))
            out = []
            for i in range(frames):
                v = round(32767 * sum(a * math.sin(2*math.pi*freq*i/rate) for freq,a in tones))
                if clipped and i == 0: v = 32767
                out.extend([v] + [0]*(channels-1))
            f.writeframes(struct.pack('<'+'h'*len(out), *out))
        return p

    def compare(self, a, b, **kwargs):
        return compare(a, b, n=2048, windows=4, **kwargs)

    def test_persistent_signal_and_common_interference(self):
        a = self.wav('on.wav', [(15000,.2),(24000,.1)])
        b = self.wav('off.wav', [(24000,.1)])
        r = self.compare(a,b)
        self.assertEqual(r['elevated_count'],1)
        elevated = next(x for x in r['peaks'] if x['status']=='ELEVATED_CANDIDATE')
        self.assertAlmostEqual(elevated['frequency_bin_hz'],15000,delta=100)
        self.assertTrue(any(x['status']=='NOT_ESTABLISHED' and abs(x['frequency_bin_hz']-24000)<100 for x in r['peaks']))
        self.assertEqual(r['on']['starts'],[0,2048,4096,6144])

    def test_identical_tone(self):
        p = self.wav('same.wav', [(15000,.25)])
        r = self.compare(p,p)
        self.assertEqual(r['elevated_count'],0)
        self.assertEqual(r['on']['sha256'],r['off']['sha256'])

    def test_harmonic_not_independent(self):
        r = self.compare(self.wav('on.wav',[(6000,.3),(18000,.1)]), self.wav('off.wav'))
        self.assertEqual(r['elevated_count'],2)
        self.assertEqual(r['peaks'][-1]['possible_harmonics_of_hz'],[6000])

    def test_clipping(self):
        r = self.compare(self.wav('on.wav',[(15000,.2)],clipped=True), self.wav('off.wav'))
        self.assertEqual(r['status'],'CLIPPED_NOT_INTERPRETABLE')
        self.assertEqual(r['elevated_count'],0)

    def test_silence(self):
        r = self.compare(self.wav('on.wav'),self.wav('off.wav'))
        self.assertEqual(r['peaks'],[])

    def test_mismatch_and_short(self):
        a = self.wav('on.wav')
        with self.assertRaisesRegex(ValueError,'match'):
            self.compare(a,self.wav('off.wav',rate=144000))
        with self.assertRaisesRegex(ValueError,'match'):
            self.compare(a,self.wav('off.wav',channels=2))
        with self.assertRaisesRegex(ValueError,'nonoverlapping'):
            self.compare(a,self.wav('off.wav',frames=8191))

    def test_nyquist_and_threshold(self):
        a = self.wav('on.wav',rate=48000)
        with self.assertRaisesRegex(ValueError,'Nyquist'):
            self.compare(a,a)
        with self.assertRaises(ValueError):
            self.compare(a,a,high=20000,min_delta_db=float('nan'))

    def test_transient_not_persistent(self):
        p = self.wav('on.wav', [(15000,.2)])
        # Erase a full last window; an intermittent peak must not pass.
        with wave.open(str(p), 'rb') as f:
            params = f.getparams(); data = f.readframes(f.getnframes())
        with wave.open(str(p), 'wb') as f:
            f.setparams(params); f.writeframes(data[:-4096] + bytes(4096))
        r = self.compare(p,self.wav('off.wav'))
        self.assertEqual(r['elevated_count'],0)
        self.assertTrue(r['peaks'])

    def test_cli_json(self):
        a = self.wav('on.wav', [(15000,.2)]); b = self.wav('off.wav')
        result = subprocess.run([sys.executable, '-B', str(Path(__file__).with_name('tx_baseline.py')),
            str(a), str(b), '--n', '2048'], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(result.stdout)['elevated_count'], 1)

    def test_absolute_floor_and_off_stronger(self):
        a = self.wav('on.wav',[(15000,.0004),(24000,.05)])
        b = self.wav('off.wav',[(24000,.1)])
        r = self.compare(a,b)
        self.assertEqual(r['elevated_count'],0)
        self.assertTrue(all(abs(x['frequency_bin_hz']-15000)>100 for x in r['peaks']))

if __name__ == '__main__': unittest.main()
