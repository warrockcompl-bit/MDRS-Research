import csv, hashlib, io, json, unittest
from field_validation import assess, upper, lower, gate


def fixture(n=120, blank='none', iron='ferrous', coin='nonferrous'):
    plan={'schema':1,'baseline':'A','candidate':'B','strata':[]}
    buf=io.StringIO();w=csv.writer(buf);w.writerow(['scenario','trial_id','configuration','truth','response'])
    for truth,response in [('blank',blank),('ferrous',iron),('nonferrous',coin)]:
        ids=[str(i) for i in range(n)]
        plan['strata'].append({'scenario':truth,'truth':truth,'trial_ids':ids,'limit':.05,**({'min_signal':.9,'min_dig_candidate':.8} if truth=='nonferrous' else {})})
        for t in ids:
            w.writerow([truth,t,'A',truth,{'blank':'none','ferrous':'ferrous','nonferrous':'nonferrous'}[truth]])
            w.writerow([truth,t,'B',truth,response])
    b=json.dumps(plan).encode();return b,buf.getvalue(),hashlib.sha256(b).hexdigest()

class FieldTest(unittest.TestCase):
    def test_upper_zero(self):self.assertAlmostEqual(upper(0,59,.05),1-.05**(1/59))
    def test_upper_boundary(self):self.assertEqual(upper(10,10,.05),1)
    def test_upper_nonzero(self):self.assertAlmostEqual(upper(6,174,.05),.0669,places=4)
    def test_lower(self):self.assertAlmostEqual(lower(10,10,.05),.05**.1)
    def test_gate(self):self.assertEqual(gate(.02,.08,.05,'max'),'INCONCLUSIVE')
    def test_pass(self):self.assertEqual(assess(*fixture(120))['status'],'PASS')
    def test_pilot(self):self.assertEqual(assess(*fixture(20))['status'],'INCONCLUSIVE')
    def test_false_blank(self):self.assertEqual(assess(*fixture(blank='mixed'))['status'],'FAIL')
    def test_false_iron(self):self.assertEqual(assess(*fixture(iron='mixed'))['status'],'FAIL')
    def test_lost_coin(self):self.assertEqual(assess(*fixture(coin='none'))['status'],'FAIL')
    def test_misidentified_coin(self):
        r=assess(*fixture(coin='ferrous'));self.assertEqual(r['status'],'FAIL');self.assertEqual(r['strata'][-4]['status'],'PASS')
    def test_both_miss(self):
        p,s,h=fixture(coin='none');s=s.replace(',A,nonferrous,nonferrous',',A,nonferrous,none');r=assess(p,s,h)
        self.assertEqual(r['status'],'FAIL');self.assertEqual(r['strata'][-4]['status'],'PASS');self.assertEqual(r['strata'][-3]['status'],'FAIL')
    def test_missing(self):
        p,s,h=fixture();r=assess(p,'\n'.join(s.splitlines()[:-1]),h);self.assertEqual(r['missing_observations'],1);self.assertEqual(r['status'],'INCONCLUSIVE');self.assertEqual(r['strata'],[])
    def test_duplicate(self):
        p,s,h=fixture();self.assertRaises(ValueError,assess,p,s+s.splitlines()[1]+'\n',h)
    def test_unplanned(self):
        p,s,h=fixture();self.assertRaises(ValueError,assess,p,s.replace('blank,0,A','blank,extra,A'),h)
    def test_digest(self):
        p,s,h=fixture();self.assertRaises(ValueError,assess,p+b' ',s,h)
    def test_bad_truth(self):
        p,s,h=fixture();self.assertRaises(ValueError,assess,p,s.replace('blank,0,A,blank','blank,0,A,ferrous'),h)
if __name__=='__main__':unittest.main()
