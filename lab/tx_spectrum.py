"""Passive TX spectrum analysis of a PCM WAV capture; no detector I/O."""
import argparse
import cmath
import json
import math
import struct
import wave


def fft(samples):
    n = len(samples)
    if not n or n & (n - 1):
        raise ValueError('FFT size must be a power of two')
    a = list(map(complex, samples))
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            a[i], a[j] = a[j], a[i]
    m = 2
    while m <= n:
        w0 = cmath.exp(-2j * math.pi / m)
        for start in range(0, n, m):
            w = 1+0j
            for k in range(start, start+m//2):
                u, v = a[k], a[k+m//2]*w
                a[k], a[k+m//2] = u+v, u-v
                w *= w0
        m *= 2
    return a


def analyze(samples, rate, low=1000, high=50000, count=12):
    n = len(samples)
    if n < 16 or n > 65536 or n & (n-1):
        raise ValueError('Use 16 to 65536 samples, power of two')
    if not 0 < low < high < rate/2 or count < 1:
        raise ValueError('Invalid band; upper limit must be below Nyquist')
    if not all(math.isfinite(x) for x in samples):
        raise ValueError('Non-finite samples')
    mean = sum(samples)/n
    window = [0.5-0.5*math.cos(2*math.pi*i/(n-1)) for i in range(n)]
    gain = sum(window)
    magnitudes = [2*abs(x)/gain for x in fft([(x-mean)*w for x,w in zip(samples,window)])[:n//2+1]]
    step = rate/n
    first = max(1, math.ceil(low/step))
    last = min(n//2-1, math.floor(high/step))
    peaks = [i for i in range(first,last+1) if magnitudes[i] > 0 and magnitudes[i] > magnitudes[i-1] and magnitudes[i] >= magnitudes[i+1]]
    peaks.sort(key=lambda i: magnitudes[i], reverse=True)
    reference = magnitudes[peaks[0]] if peaks else 0
    result = []
    for i in peaks[:count]:
        # Log-parabolic interpolation estimates the frequency between FFT bins.
        l,c,r = (math.log(max(magnitudes[k],1e-300)) for k in (i-1,i,i+1))
        den = l-2*c+r
        shift = max(-0.5,min(0.5,0.5*(l-r)/den)) if den else 0
        result.append({'frequency_hz': round((i+shift)*step, 3), 'bin_amplitude_fs': magnitudes[i], 'relative_db': 20*math.log10(magnitudes[i]/reference)})
    return {'sample_rate_hz':rate,'samples':n,'bin_width_hz':step,'band_hz':[low,high], 'peak_abs_fs':max(abs(x) for x in samples), 'clipping_suspected':any(abs(x)>=32767/32768 for x in samples), 'peaks':result, 'notes':'FFT peaks may be harmonics or interference, not independent transmit frequencies. Amplitudes are not calibrated coil voltage.'}


def analyze_wav(path, n=32768, start=0, channel=0, low=1000, high=50000, count=12):
    if n < 16 or n > 65536 or n & (n-1) or start < 0:
        raise ValueError('Invalid FFT length or start frame')
    with wave.open(str(path),'rb') as f:
        if f.getsampwidth()!=2 or f.getcomptype()!='NONE':
            raise ValueError('Use uncompressed 16-bit PCM WAV')
        channels, rate = f.getnchannels(),f.getframerate()
        if not 0 <= channel < channels or start+n > f.getnframes():
            raise ValueError('Invalid channel or insufficient frames')
        f.setpos(start)
        data=f.readframes(n)
    if len(data)!=2*n*channels:
        raise ValueError('Truncated PCM data')
    vals=struct.unpack('<'+'h'*(n*channels),data)
    result=analyze([v/32768 for v in vals[channel::channels]],rate,low,high,count)
    result.update({'channel':channel,'start_frame':start})
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('wav'); p.add_argument('--n',type=int,default=32768); p.add_argument('--start',type=int,default=0); p.add_argument('--channel',type=int,default=0); p.add_argument('--low',type=float,default=1000); p.add_argument('--high',type=float,default=50000); p.add_argument('--count',type=int,default=12)
    a=p.parse_args()
    try:
        print(json.dumps(analyze_wav(a.wav,a.n,a.start,a.channel,a.low,a.high,a.count),indent=2,allow_nan=False))
    except (ValueError, OSError, wave.Error) as e:
        p.error(str(e))
