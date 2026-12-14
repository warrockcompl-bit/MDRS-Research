"""Synthetic raw PCM24 audit; optional 4:1 filter, no factory evidence.
Run from repository: python xterra_iq_decimation_audit.py
"""
import ctypes as ct
import json
import math
import os
import numpy as np
from scipy.signal import firwin, freqz
from native_workspace import native_workspace
from test_xterra_ref_stream import build as build_demod, init as init_demod, Result
from test_xterra_iq_decimator_v145 import build as build_dec, init as init_dec, push


def replay(lib, dec, fs, carrier, fm, kind='tone', signal_gate=0):
    n=fs//120; short=n//4
    t=np.arange(fs*2)/fs
    # Coherent reference, complex signal envelope amplitude 0.02 relative
    # to reference, translated to signed PCM24 with independent rounding.
    if kind=='tone': env=.02*np.exp(2j*np.pi*fm*t)
    else: env=.02*np.exp(-.5*((t-1)/fm)**2)
    c=np.cos(2*np.pi*carrier*t); s=np.sin(2*np.pi*carrier*t)
    b=np.rint(2**23*.3*c).astype(np.int32)
    a=np.rint(2**23*.3*(env.real*c+env.imag*s)).astype(np.int32)
    states=[init_demod(lib,fs,carrier,n,sl=signal_gate),init_demod(lib,fs,carrier,short,sl=signal_gate)]
    out=[Result(),Result()]; d=init_dec(dec); values=[[],[]];counts=[0,0]; invalid=[0,0]
    for j,(x,y) in enumerate(zip(a.tolist(),b.tolist())):
        for k,st in enumerate(states):
            rc=lib.xr_push(ct.byref(st),j,1,x,y,ct.byref(out[k]))
            if rc not in (1,2):continue
            counts[k]+=1;invalid[k]+=rc==2
            z=complex(out[k].i,out[k].q)
            if k==0:
                if rc==1:values[0].append(((j-(n-1)/2)/fs,z))
            else:
                status,v,seq=push(dec,d,counts[k]-1,z,rc==1)
                if status==1:values[1].append(((seq*short+(short-1)/2)/fs,v))
    vals=[]
    for seq in values:
        tm=np.array([x[0] for x in seq]);z=np.array([x[1] for x in seq]);mask=(tm>=.4)&(tm<=1.6)
        if not mask.any():vals.append(None);continue
        if kind=='tone':
            alias=(fm+60)%120-60
            # RMS also detects image leakage not captured by a single phasor.
            vals.append({'rms':float(np.sqrt(np.mean(abs(z[mask])**2))),'alias_projection':float(abs(np.mean(z[mask]*np.exp(-2j*np.pi*alias*tm[mask])))), 'outputs':len(z)})
        else:vals.append({'peak':float(max(abs(z[mask]))),'outputs':len(z)})
    return {'fs':fs,'carrier':carrier,'modulation_hz' if kind=='tone' else 'pulse_sigma_s':fm,'kind':kind,'signal_gate':signal_gate,'blocks':counts,'invalid':invalid,'standard':vals[0],'filtered':vals[1]}


def main():
    h=firwin(49,35,fs=480,window=('kaiser',5.65));f,r=freqz(h,worN=65536,fs=480);a=abs(r)
    with native_workspace() as (tmp, load):
        lib=build_demod(tmp/'raw.so',os.environ.get('XR_CC','gcc'), load=load);dec=build_dec(tmp/'dec.so', load=load)
        rows=[replay(lib,dec,48000,5000,fm) for fm in [2,10,15,30,55,65,75,95,115,125,175,235,475,485]]
        rows += [replay(lib,dec,48000,5000,s,'pulse') for s in [.01,.025,.05,.1]]
        rows += [replay(lib,dec,96000,15000,fm) for fm in [10,65,115,475]]
        rows += [replay(lib,dec,48000,5000,115,signal_gate=.005)]
    result={'scope':'synthetic PCM24; assumed rates 120/480 Hz; no factory qualification','passband_min_db':float(20*np.log10(a[f<=15].min())), 'stopband_max_db':float(20*np.log10(a[f>=60].max())), 'group_delay_ms':50,'rows':rows}
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
