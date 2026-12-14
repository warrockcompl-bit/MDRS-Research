"""Synthetic replay of weighted LS; historical baseline read from v145 JSON."""
import json
from pathlib import Path
import numpy as np
from xterra_weighted_decimation import weighted_iq


def replay(fs,carrier,fm,kind='tone',dc=0,order=3,taps=49):
    t=np.arange(2*fs)/fs
    env=.02*np.exp(2j*np.pi*fm*t) if kind=='tone' else .02*np.exp(-.5*((t-1)/fm)**2)
    c=np.cos(2*np.pi*carrier*t);s=np.sin(2*np.pi*carrier*t)
    a=np.rint(2**23*(dc+.3*(env.real*c+env.imag*s))).astype(np.int32)
    b=np.rint(2**23*(-dc+.3*c)).astype(np.int32)
    tm,z=weighted_iq(a,b,fs,carrier,order,taps)
    mask=(tm>=.4)&(tm<=1.6)
    return float(np.sqrt(np.mean(abs(z[mask])**2)) if kind=='tone' else np.max(abs(z[mask])))


def main():
    old=json.loads(Path(__file__).with_name('xterra_iq_decimation_v145.json').read_text())
    rows=[]
    for r in old['rows']:
        if r['signal_gate']:continue
        kind=r['kind']; fm=r['modulation_hz' if kind=='tone' else 'pulse_sigma_s'];key='rms' if kind=='tone' else 'peak'
        rows.append({'fs':r['fs'],'carrier':r['carrier'],'kind':kind,'fm':fm,'standard':r['standard'][key],'v145':r['filtered'][key],**{f'order{o}_taps{p}':replay(r['fs'],r['carrier'],fm,kind,order=o,taps=p) for o,p in [(2,49),(3,49),(3,33),(4,49)]}})
    extra=[{'fs':fs,'carrier':fc,'fm':f,'dc':.5,'value':replay(fs,fc,f,dc=.5)} for fs,fc in [(48000,5123.4),(96000,14987.3)] for f in [2,10,115,475,485,955]]
    print(json.dumps({'scope':'synthetic PCM24, no device validation','rows':rows,'noncoherent_dc':extra},indent=2))
if __name__=='__main__':main()
