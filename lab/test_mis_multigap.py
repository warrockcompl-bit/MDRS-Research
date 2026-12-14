import itertools,unittest
import numpy as np
from native_workspace import native_workspace
from mis_multigap import load_lib,drops,survives
from mis_stream_replay import build

class MultiGapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build_dir, load = cls.enterClassContext(native_workspace());p=cls.build_dir
        cls.base=build(p/'base.so',('-DMIS_EMBEDDED','-ffp-contract=off'), load=load);cls.lib=load_lib(p/'drops.so', load=load)

    def test_exhaustive_small_interval_families(self):
        # Independent exhaustive minimum point cover vs chronological greedy.
        n=4;intervals=[(a,b) for a in range(n) for b in range(a,n)]
        choices=[p for k in range(n+1) for p in itertools.combinations(range(n),k)]
        for mask in range(1<<len(intervals)):
            active=[v for i,v in enumerate(intervals) if mask>>i&1]
            greedy=[]
            for a,b in sorted(active,key=lambda x:x[1]):
                if not greedy or greedy[-1]<a:greedy.append(b)
            best=next(p for p in choices if all(any(a<=x<=b for x in p) for a,b in active))
            self.assertEqual(len(greedy),len(best))

    def test_two_isolated_objects(self):
        t=np.arange(900);z=np.exp(-.5*((t-220)/8)**2)+np.exp(-.5*((t-650)/8)**2)
        z=z.astype(complex);axis=(1.,0.);limit=1.
        pts=drops(self.lib,z,axis,limit);self.assertGreaterEqual(len(pts),2)
        self.assertFalse(survives(self.base,z,axis,limit,pts))
        for j in range(len(pts)):self.assertTrue(survives(self.base,z,axis,limit,pts[:j]+pts[j+1:]))

    def test_no_alarm(self):
        self.assertEqual(drops(self.lib,np.zeros(500,dtype=complex),(1.,0.),1.),[])

    def test_invalid(self):
        with self.assertRaises(ValueError):drops(self.lib,np.array([complex(float('nan'))]),(1.,0.),1.)

if __name__=='__main__':unittest.main()
