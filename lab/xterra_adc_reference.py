"""Offline stereo PCM24 relative demodulation; no device access or Minelab protocol.
Channel roles and thresholds must be supplied from independently validated measurements.
"""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import tempfile
from xterra_adc_bridge import Demodulator, capture_signature, open_capture_signature, verify_capture


class ReferenceDemodulator:
    def __init__(self, fs, carrier, block, min_reference, max_reference_residual, max_signal_residual=0):
        self.demod = Demodulator(fs, carrier, block)
        if not math.isfinite(min_reference) or not 1e-9 <= min_reference <= 1:
            raise ValueError('reference amplitude floor must be in [1e-9,1]')
        if not math.isfinite(max_reference_residual) or not 0 < max_reference_residual <= 1:
            raise ValueError('reference relative residual ceiling must be in (0,1]')
        if not math.isfinite(max_signal_residual) or not 0 <= max_signal_residual <= 1:
            raise ValueError('signal relative residual ceiling must be in [0,1]')
        if max_reference_residual*max_reference_residual == 0 or (max_signal_residual > 0 and max_signal_residual*max_signal_residual == 0):
            raise ValueError('positive residual ceiling squared must be representable')
        self.signal_ceiling = max_signal_residual
        self.floor = min_reference
        self.ceiling = max_reference_residual

    def fit(self, signal, reference, start):
        s, r = self.demod.fit(signal, start), self.demod.fit(reference, start)
        result = dict(quality_ok=0, reason='', i=None, q=None, amplitude=None,
                      phase_deg=None, reference_amplitude=None, reference_relative_residual=None,
                      signal_rail_hits=s['rail_hits'], reference_rail_hits=r['rail_hits'])
        if not s['quality_ok'] or not r['quality_ok']:
            result['reason'] = 'rail_hit'
            return result
        zr = complex(r['i'], r['q'])
        amp = abs(zr)
        result['reference_amplitude'] = amp
        if amp < self.floor:
            result['reason'] = 'weak_reference'
            return result
        residual = r['residual_rms']/amp
        result['reference_relative_residual'] = residual
        if residual > self.ceiling:
            result['reason'] = 'reference_residual'
            return result
        if self.signal_ceiling and s['residual_rms']/amp > self.signal_ceiling:
            result['reason'] = 'signal_residual'
            return result
        z = complex(s['i'], s['q'])/zr
        # Zero response has no defined phase. Do not turn it into an arbitrary ID.
        result.update(quality_ok=1, reason='ok', i=z.real, q=z.imag,
                      amplitude=abs(z), phase_deg=math.degrees(math.atan2(z.imag,z.real)) if abs(z)>0 else None)
        return result


def replay(source, dest, fs, carrier, block, signal_channel, min_reference, max_reference_residual, max_signal_residual=0):
    if type(signal_channel) is not int or signal_channel not in (0,1):
        raise ValueError('explicit stereo signal channel must be 0 or 1')
    d = ReferenceDemodulator(fs,carrier,block,min_reference,max_reference_residual,max_signal_residual)
    source, dest = Path(source), Path(dest)
    if not source.is_file() or dest.exists() or dest.is_symlink():
        raise ValueError('existing input and new output path required')
    signature = capture_signature(source.stat())
    size = signature[2]
    if size % 6 or size < block*6:
        raise ValueError('complete stereo PCM24 frames and at least one block required')
    count = invalid = tail = 0
    tmp = None
    try:
        with source.open('rb') as inp, tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',newline='',dir=dest.parent,delete=False) as out:
            tmp = Path(out.name)
            handle_signature = open_capture_signature(inp, signature)
            writer = None
            while True:
                raw = inp.read(block*6)
                if len(raw)%6:
                    raise ValueError('partial stereo frame during replay')
                if len(raw)<block*6:
                    tail=len(raw)//6
                    break
                channels = [[int.from_bytes(raw[k+3*c:k+3*c+3],'little',signed=True) for k in range(0,len(raw),6)] for c in (0,1)]
                row = dict(sequence=count,first_sample=count*block,last_sample=(count+1)*block-1,
                           **d.fit(channels[signal_channel],channels[1-signal_channel],count*block))
                if writer is None:
                    writer=csv.DictWriter(out,fieldnames=list(row));writer.writeheader()
                writer.writerow(row); count+=1; invalid+=not row['quality_ok']
            verify_capture(inp, source, signature, handle_signature, (count*block+tail)*6)
        os.link(tmp,dest)
    finally:
        if tmp is not None: tmp.unlink(missing_ok=True)
    return dict(blocks=count,invalid_blocks=invalid,discarded_tail_frames=tail,
                input_rate_hz=fs,output_rate_hz=fs/block,carrier_hz=carrier,
                signal_channel=signal_channel,reference_channel=1-signal_channel,
                min_reference=min_reference,max_reference_residual=max_reference_residual,
                max_signal_residual=max_signal_residual, units='complex signal/reference ratio',calibration_validated=False,device_compatible=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path);p.add_argument('output',type=Path)
    for name in ('fs','carrier','block','signal-channel'):
        p.add_argument('--'+name,type=int,required=True)
    for name in ('min-reference','max-reference-residual'):
        p.add_argument('--'+name,type=float,required=True)
    p.add_argument('--max-signal-residual',type=float,default=0)
    a=p.parse_args()
    try:
        result=replay(a.input,a.output,a.fs,a.carrier,a.block,a.signal_channel,a.min_reference,a.max_reference_residual,a.max_signal_residual)
    except (OSError,ValueError) as e: p.exit(2,f'ERROR: {e}\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__': main()
