"""Synthetic end-to-end host test; not a detector calibration."""
import ctypes as ct
import math
import unittest
from native_workspace import native_workspace
from mis_input_audit import Input, Result, adapter
from xterra_adc_bridge import Demodulator, SCALE, MAX24

class IntegrationTests(unittest.TestCase):
    def test_adc_to_c99_boundary(self):
        with native_workspace() as (tmp, load):
            lib=adapter(tmp/'adapter.so', load=load)
            actual,ideal=Input(),Input()
            # Explicit synthetic rate and threshold; do not reuse MIS2019 calibration.
            for state in (actual,ideal):
                self.assertEqual(lib.mis_input_init(ct.byref(state),120000,120000,1.,0.,.02),0)
            d=Demodulator(48000,5000,400)
            max_error=0.; alarm_count=0
            for n in range(400):
                i=.2*math.exp(-((n-260)/25)**2);q=.04;dc=.1
                wave=[round(SCALE*(dc+i*math.cos(math.tau*((n*400+j)*5000%48000)/48000)+q*math.sin(math.tau*((n*400+j)*5000%48000)/48000))) for j in range(400)]
                if n==100: wave[15]=MAX24
                row=d.fit(wave,n*400)
                a,b=Result(),Result();ok=row['quality_ok']
                ra=lib.mis_input_push(ct.byref(actual),n,ok,row['i'] or 0.,row['q'] or 0.,ct.byref(a))
                rb=lib.mis_input_push(ct.byref(ideal),n,ok,i,q,ct.byref(b))
                self.assertEqual((ra,a.alarm,a.flags,a.missing),(rb,b.alarm,b.flags,b.missing))
                if n==100:self.assertEqual(ra,1)
                if n==101:self.assertEqual(ra,2)
                max_error=max(max_error,abs(a.score-b.score));alarm_count+=a.alarm
            self.assertLess(max_error,1e-6)
            self.assertGreater(alarm_count,0)

if __name__=='__main__':unittest.main()
