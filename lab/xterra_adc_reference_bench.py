"""Reproducible synthetic comparison. No inferred Minelab channel mapping."""
import json
import math
from xterra_adc_bridge import SCALE
from xterra_adc_reference import ReferenceDemodulator


def wave(fs,f,n,start,i,q,gain=1):
    return [round(SCALE*(.08+gain*(i*math.cos(math.tau*f*(start+k)/fs)+q*math.sin(math.tau*f*(start+k)/fs)))) for k in range(n)]


def phase_error(z,target):
    return abs(math.degrees(math.atan2((z/target).imag,(z/target).real)))


def benchmark():
    rows=[]
    sig=complex(.21,-.13);ref=complex(.3,.2);target=sig/ref
    for drift in (0,.1,1,5,20):
        a=[];b=[];amp=[];rejected=0;cases=0
        for fs in (48000,96000,192000):
            for f in (5000,8000,10000,15000):
                n=fs//120;d=ReferenceDemodulator(fs,f,n,.05,.1)
                for sign in (-1,1):
                    for t in (0,.1,.25,.5,1):
                        start=round(t*fs);freq=f+sign*drift
                        s=wave(fs,freq,n,start,sig.real,sig.imag)
                        r=wave(fs,freq,n,start,ref.real,ref.imag)
                        raw=d.demod.fit(s,start);out=d.fit(s,r,start);cases+=1
                        a.append(phase_error(complex(raw['i'],raw['q']),sig))
                        if out['quality_ok']:
                            b.append(phase_error(complex(out['i'],out['q']),target))
                            amp.append(abs(out['amplitude']/abs(target)-1)*100)
                        else: rejected+=1
        rows.append(dict(drift_hz=drift,cases=cases,rejected=rejected,max_absolute_phase_error_deg=max(a),max_relative_phase_error_deg=max(b,default=None),max_relative_amplitude_error_pct=max(amp,default=None)))
    return dict(synthetic_only=True,reference_floor=.05,reference_residual_ceiling=.1,rows=rows,skew_one_sample_deg={str(f):360*f/48000 for f in (5000,8000,10000,15000)})

if __name__=='__main__':print(json.dumps(benchmark(),indent=2,allow_nan=False))
