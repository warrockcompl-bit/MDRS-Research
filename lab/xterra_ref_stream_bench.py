"""Re-run all 600 v0.115 scenarios against the C streaming implementation."""
import ctypes as ct
import json
import math
from native_workspace import native_workspace
from test_xterra_ref_stream import build,init,feed,State
from xterra_adc_reference import ReferenceDemodulator
from xterra_adc_reference_bench import wave

def benchmark():
    summary=[]
    with native_workspace() as (tmp, load):
        lib=build(tmp/'stream.so', load=load)
        for drift in (0,.1,1,5,20):
            row=dict(drift_hz=drift,cases=0,accepted=0,rejected=0,status_mismatches=0,max_complex_ratio_error=0.)
            for fs in (48000,96000,192000):
                for f in (5000,8000,10000,15000):
                    n=fs//120;d=ReferenceDemodulator(fs,f,n,.05,.1)
                    for sign in (-1,1):
                        for t in (0,.1,.25,.5,1):
                            start=round(t*fs);freq=f+sign*drift
                            a=wave(fs,freq,n,start,.21,-.13);b=wave(fs,freq,n,start,.3,.2)
                            p=d.fit(a,b,start);rc,r=feed(lib,init(lib,fs,f,n),a,b,start)
                            row['cases']+=1;row['status_mismatches']+=int(rc!=(1 if p['quality_ok'] else 2))
                            if rc==1:
                                row['accepted']+=1
                                if p['quality_ok']:row['max_complex_ratio_error']=max(row['max_complex_ratio_error'],abs(complex(r.i,r.q)-complex(p['i'],p['q'])))
                            else:row['rejected']+=1
            if not row['accepted']:row['max_complex_ratio_error']=None
            summary.append(row)
    return dict(synthetic_only=True,device_compatible=False,host_demod_state_bytes=ct.sizeof(State),rows=summary)
if __name__=='__main__':print(json.dumps(benchmark(),indent=2,allow_nan=False))
