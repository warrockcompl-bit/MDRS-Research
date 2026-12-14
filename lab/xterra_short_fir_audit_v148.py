"""Host-only FIR response and synthetic pulse comparison; no device evidence."""
import json
import numpy as np
from scipy.signal import firwin, remez, minimum_phase, freqz, group_delay, lfilter

def audit():
    h=firwin(49,35,fs=480,window=('kaiser',5.65))
    g=remez(41,[0,15,55,240],[1,0],weight=[1,1],fs=480);g/=g.sum()
    m=minimum_phase(h,half=False,n_fft=262144);m/=m.sum()
    f=np.linspace(0,240,24001);t=np.arange(480)/480;out={}
    for name,k in [('linear49',h),('linear41',g),('minimum49',m)]:
        _,z=freqz(k,worN=f,fs=480);db=20*np.log10(np.maximum(abs(z),1e-300));_,gd=group_delay((k,1),w=f[f<=15],fs=480)
        pulses=[]
        for sigma in [.005,.01,.025,.05,.1]:
            y=lfilter(k,[1],np.exp(-.5*((t-.4)/sigma)**2));p=int(np.argmax(y));pulses.append(dict(sigma_ms=sigma*1000,peak=float(y[p]),minimum=float(y.min()),peak_delay_ms=float((t[p]-.4)*1000)))
        out[name]=dict(taps=len(k),pass_max_abs_db=float(max(abs(db[f<=15]))),stop_max_db=float(max(db[f>=55])),pass_group_delay_ms=[float(gd.min()/480*1000),float(gd.max()/480*1000)],tones_db={str(i):float(db[i*100]) for i in [15,20,25,30,35,40,45,50,55,65,75,95,115,125,175,235]},pulses=pulses)
    return out
if __name__=='__main__':print(json.dumps(audit(),indent=2))
