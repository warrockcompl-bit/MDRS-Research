import csv, math, struct, tempfile, unittest, wave
from pathlib import Path
from bench_analysis import spectrum_series, paired_report, wilson

class BenchTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def wav(self,tones,rate=192000,frames=32768):
        p=self.root/'x.wav'
        with wave.open(str(p),'wb') as f:
            f.setparams((1,2,rate,0,'NONE',''))
            f.writeframes(b''.join(struct.pack('<h',round(32767*sum(a*math.sin(2*math.pi*freq*i/rate) for freq,a in tones))) for i in range(frames)))
        return p
    def csv(self,rows):
        p=self.root/'x.csv'
        with p.open('w',newline='') as f:
            w=csv.writer(f);w.writerow(['trial_id','scenario','configuration','hit','target_id']);w.writerows(rows)
        return p
    def test_harmonics(self):
        r=spectrum_series(self.wav([(5000,.4),(15000,.2)]),windows=4)
        self.assertEqual(len(r['peaks']),2)
        self.assertEqual(r['peaks'][1]['possible_harmonics_of_hz'],[r['peaks'][0]['frequency_hz']])
        self.assertEqual(r['peaks'][0]['presence_fraction'],1)
    def test_nonharmonic(self):
        r=spectrum_series(self.wav([(15000,.4),(42000,.2)]),windows=4)
        self.assertEqual(len(r['peaks']),2);self.assertFalse(r['peaks'][1]['possible_harmonics_of_hz'])
    def test_silence(self): self.assertEqual(spectrum_series(self.wav([]),windows=2)['peaks'],[])
    def test_nyquist(self):
        with self.assertRaises(ValueError): spectrum_series(self.wav([],48000))
    def test_invalid_windows(self):
        with self.assertRaises(ValueError): spectrum_series(self.wav([]),windows=0)
    def test_paired(self):
        p=self.csv([['1','coin','A','1','20'],['1','coin','B','0',''],['2','coin','A','1','24'],['2','coin','B','1','42']]);r=paired_report(p,'A','B')['scenarios']['coin'];self.assertEqual(r['only_a'],1);self.assertEqual(r['hit_rate_difference_a_minus_b'],.5);self.assertEqual(r['configurations']['A']['id_mad'],2)
    def test_missing(self):
        with self.assertRaises(ValueError): paired_report(self.csv([['1','coin','A','1','20']]),'A','B')
    def test_duplicate(self):
        with self.assertRaises(ValueError): paired_report(self.csv([['1','coin','A','1','20']]*2),'A','B')
    def test_blank(self):
        r=paired_report(self.csv([['1','blank','A','0',''],['1','blank','B','0','']]),'A','B');self.assertIsNone(r['scenarios']['blank']['configurations']['A']['id_mad'])
    def test_invalid_fft(self):
        with self.assertRaises(ValueError): spectrum_series(self.wav([]),n=0)
    def test_incomplete_csv(self):
        with self.assertRaises(ValueError): paired_report(self.csv([['1','coin','A','1']]),'A','B')
    def test_wilson(self):
        lo,hi=wilson(10,10);self.assertAlmostEqual(lo,.722467,places=5);self.assertAlmostEqual(hi,1)
if __name__=='__main__': unittest.main()
