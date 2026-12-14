"""Synthetic C99/Python aligned replay. Reuses the host-test ctypes adapter."""
import ctypes as C
import json
import numpy as np
from native_workspace import native_workspace
from test_xterra_weighted_stream_v147 import Tests, XDResult
from xterra_weighted_decimation import weighted_iq


def replay():
    with native_workspace() as (path, load):
        Tests.configure_native(path, load)
        helper=Tests();rows=[]
        for fs,fc,mod in [(48000,5000,475),(48000,5000,485),(48000,5123.4,10),(96000,14987.3,485),(96000,15000,475)]:
            h=fs//480;a,b=helper.signals(fs,fc,fs*2,mod)
            ends,st,out=helper.batch(helper.state(fs,fc),a,b)
            if not np.all(st==1):raise RuntimeError('invalid weighted fit')
            d=(C.c_double*((helper.lib.size_d()+7)//8))()
            if helper.lib.xd_init(d,480000,120000):raise RuntimeError('decimator init')
            z=[];times=[]
            for k,r in enumerate(out):
                y=XDResult();status=helper.lib.xd_push(d,k,1,r.i,r.q,C.byref(y))
                if status==1:
                    z.append(complex(y.i,y.q));times.append((int(ends[k])-24*h-1.5*(h-1))/fs)
                elif status!=0:raise RuntimeError('invalid decimator result')
            tm,expected=weighted_iq(a[3*h:],b[3*h:],fs,fc)
            z=np.array(z);times=np.array(times)
            np.testing.assert_allclose(times,tm+3*h/fs,atol=1e-14,rtol=0)
            np.testing.assert_allclose(z,expected,atol=3e-12,rtol=0)
            m=(times>=.4)&(times<=1.6)
            rows.append(dict(fs=fs,carrier=fc,mod=mod,frames=len(a),output=len(z),invalid=int(np.sum(st!=1)),rms=float(np.sqrt(np.mean(abs(z[m])**2))),max_delta=float(np.max(abs(z-expected)))))
        return rows

if __name__=='__main__':print(json.dumps(replay(),indent=2))
