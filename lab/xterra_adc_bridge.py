"""Offline candidate bridge: exported PCM samples -> block-wise coherent I/Q.
Not a Minelab wire protocol. No USB, device I/O, firmware writing or ADC setup.
Input is explicitly exported signed packed little-endian 24-bit PCM, not I2S slots.
"""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import tempfile
import stat

MIN24 = -(1 << 23)
MAX24 = (1 << 23) - 1
SCALE = float(1 << 23)


def capture_signature(st):
    if not stat.S_ISREG(st.st_mode):
        raise ValueError('regular capture file required')
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def open_capture_signature(inp, path_signature):
    handle_signature = capture_signature(os.fstat(inp.fileno()))
    # Windows can report different ctime values for a path and its open handle.
    if handle_signature[:4] != path_signature[:4]:
        raise ValueError('input changed before replay')
    return handle_signature


def verify_capture(inp, source, path_signature, handle_signature, consumed):
    if (consumed != path_signature[2]
            or capture_signature(os.fstat(inp.fileno())) != handle_signature
            or capture_signature(source.stat()) != path_signature):
        raise ValueError('input changed during replay; no output published')


class Demodulator:
    """Fit x = dc + I*cos(w*n) + Q*sin(w*n), phase referenced to sample zero.

    Disjoint complete blocks; output timestamp corresponds to last sample.
    Input normalized to ADC full scale. Calibration for MIS DSP is not transferable.
    """
    def __init__(self, fs, carrier, block):
        if not all(type(v) is int for v in (fs, carrier, block)):
            raise ValueError('integer Hz and block size required')
        if not 1 <= fs <= 192000 or not 0 < carrier * 2 < fs:
            raise ValueError('carrier must be below Nyquist; fs <= 192000')
        if not 8 <= block <= 65536 or block * carrier < 2 * fs:
            raise ValueError('block must include at least two carrier periods')
        self.fs, self.carrier, self.block = fs, carrier, block
        c = [math.cos(math.tau * ((j * carrier) % fs) / fs) for j in range(block)]
        s = [math.sin(math.tau * ((j * carrier) % fs) / fs) for j in range(block)]
        self.mc, self.ms = math.fsum(c)/block, math.fsum(s)/block
        self.c = [v-self.mc for v in c]
        self.s = [v-self.ms for v in s]
        self.cc = math.fsum(v*v for v in self.c)
        self.ss = math.fsum(v*v for v in self.s)
        self.cs = math.fsum(a*b for a,b in zip(self.c,self.s))
        self.det = self.cc*self.ss-self.cs*self.cs
        if self.det <= 1e-6 * (self.cc+self.ss)**2:
            raise ValueError('ill-conditioned demodulation basis')

    def fit(self, samples, start):
        if type(start) is not int or start < 0 or len(samples) != self.block:
            raise ValueError('complete block and nonnegative sample index required')
        if any(type(x) is not int or not MIN24 <= x <= MAX24 for x in samples):
            raise ValueError('invalid signed PCM24 value')
        clipped = sum(x == MIN24 or x == MAX24 for x in samples)
        if clipped:
            return {'quality_ok':0, 'i':None, 'q':None, 'dc':None,
                    'residual_rms':None, 'rail_hits':clipped}
        # PCM24 differences are exact in binary64. Remove DC before the dot
        # products; otherwise a constant offset leaks through rounded basis sums.
        origin = samples[0]
        x = [(v-origin)/SCALE for v in samples]
        mean = math.fsum(x)/self.block
        xc = math.fsum(v*c for v,c in zip(x,self.c))
        xs = math.fsum(v*s for v,s in zip(x,self.s))
        a = (xc*self.ss-xs*self.cs)/self.det
        b = (xs*self.cc-xc*self.cs)/self.det
        dc = origin/SCALE+mean-a*self.mc-b*self.ms
        theta = math.tau*((start*self.carrier)%self.fs)/self.fs
        ct, st = math.cos(theta), math.sin(theta)
        residual = math.sqrt(math.fsum((v-mean-a*c-b*s)**2 for v,c,s in zip(x,self.c,self.s))/self.block)
        return {'quality_ok':1,'i':a*ct-b*st,'q':a*st+b*ct,'dc':dc,
                'residual_rms':residual,'rail_hits':0}


def replay(source, dest, fs, carrier, block, channels, channel):
    """Stream a local capture into a new CSV. Reject partial frames; report tail."""
    source, dest = Path(source), Path(dest)
    if type(channels) is not int or type(channel) is not int or channels not in (1,2) or not 0 <= channel < channels:
        raise ValueError('explicit channel index must match mono/stereo export')
    if not source.is_file() or dest.exists() or dest.is_symlink():
        raise ValueError('existing input and new output path required')
    d = Demodulator(fs, carrier, block)
    frame_bytes = 3*channels
    signature = capture_signature(source.stat())
    if signature[2] % frame_bytes:
        raise ValueError('input is not an integral number of PCM24 frames')
    if signature[2] < block*frame_bytes:
        raise ValueError('input has no complete demodulation block')
    names = ['sequence','first_sample','last_sample','quality_ok','i','q','dc','residual_rms','rail_hits']
    count = invalid = tail = 0
    tmp = None
    try:
        with source.open('rb') as inp, tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',newline='',dir=dest.parent,delete=False) as out:
            tmp=Path(out.name)
            handle_signature = open_capture_signature(inp, signature)
            writer=csv.DictWriter(out, fieldnames=names)
            writer.writeheader()
            while True:
                raw=inp.read(block*frame_bytes)
                if len(raw)%frame_bytes:
                    raise ValueError('partial PCM24 frame during replay')
                if len(raw)<block*frame_bytes:
                    tail=len(raw)//frame_bytes
                    break
                values=[int.from_bytes(raw[k+3*channel:k+3*channel+3], 'little', signed=True) for k in range(0,len(raw),frame_bytes)]
                start=count*block
                row=d.fit(values,start)
                writer.writerow(dict(sequence=count,first_sample=start,last_sample=start+block-1,**row))
                invalid+=not row['quality_ok'];count+=1
            verify_capture(inp, source, signature, handle_signature, (count*block+tail)*frame_bytes)
        # Exclusive creation without overwriting another process's file.
        os.link(tmp,dest)
    finally:
        if tmp is not None: tmp.unlink(missing_ok=True)
    return {'blocks':count,'invalid_blocks':invalid,'discarded_tail_frames':tail,
            'input_rate_hz':fs,'output_rate_hz':fs/block,'carrier_hz':carrier,
            'channel':channel,'phase_reference':'sample_zero_cos_plus_sin',
            'calibration_validated':False,'device_compatible':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path);p.add_argument('output',type=Path)
    for name in ('fs','carrier','block','channels','channel'):
        p.add_argument('--'+name,type=int,required=True)
    a=p.parse_args()
    try: result=replay(a.input,a.output,a.fs,a.carrier,a.block,a.channels,a.channel)
    except (ValueError,OSError) as exc: p.exit(2,f'ERROR: {exc}\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__': main()
