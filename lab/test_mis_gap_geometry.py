import unittest
from mis_gap_geometry import loss_interval

class GapGeometryTests(unittest.TestCase):
    def test_all_intervals_small_examples(self):
        # Every subset of valid intervals for a short 4-sample signal.
        n=4
        windows=[(a,b) for a in range(n) for b in range(a,n)]
        for bits in range(1<<len(windows)):
            w=[v for j,v in enumerate(windows) if bits & (1<<j)]
            first=min((b for a,b in w),default=-1)
            last=max((a for a,b in w),default=-1)
            for length in range(1,n+1):
                result=loss_interval(n,length,first,last)
                actual=[g for g in range(n-length+1) if w and all(a<g+length and b>=g for a,b in w)]
                self.assertEqual(actual,list(range(result[0],result[1]+1)) if result else [])
    def test_invalid_length(self):
        for length in (0,5):
            with self.assertRaises(ValueError):loss_interval(4,length,2,1)

if __name__=='__main__':unittest.main()
