#!/usr/bin/env python3
"""Compare passive pickup PCM WAV captures with detector ON and OFF (offline)."""
import argparse
import hashlib
import json
import math
import statistics
import struct
import wave
from pathlib import Path

from tx_spectrum import fft


def _hash(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest() if hasattr(hashlib, 'file_digest') else _legacy_hash(f)


def _legacy_hash(f):
    h = hashlib.sha256()
    for block in iter(lambda: f.read(1024 * 1024), b''):
        h.update(block)
    return h.hexdigest()


def _capture(path, n, windows, channel, low, high):
    """Use separated, full windows; absolute bin magnitudes in PCM full-scale units."""
    with wave.open(str(path), 'rb') as f:
        rate, channels, frames = f.getframerate(), f.getnchannels(), f.getnframes()
        if f.getsampwidth() != 2 or f.getcomptype() != 'NONE':
            raise ValueError('Require uncompressed signed PCM16 WAV')
        if not 0 <= channel < channels or high >= rate / 2:
            raise ValueError('Invalid channel or band at/above Nyquist')
        if frames < n * windows:
            raise ValueError('Not enough frames for nonoverlapping windows')
        starts = [i * (frames - n) // (windows - 1) for i in range(windows)]
        weights = [0.5 - 0.5 * math.cos(2 * math.pi * i / (n - 1)) for i in range(n)]
        scale = 2 / sum(weights)
        spectra, clipped = [], []
        for start in starts:
            f.setpos(start)
            raw = f.readframes(n)
            if len(raw) != n * channels * 2:
                raise ValueError('Truncated PCM data')
            vals = struct.unpack('<' + 'h' * (n * channels), raw)[channel::channels]
            clipped.append(any(x in (-32768, 32767) for x in vals))
            mean = sum(vals) / n
            bins = fft([(v - mean) / 32768 * w for v, w in zip(vals, weights)])
            spectra.append([scale * abs(x) for x in bins[:n // 2 + 1]])
    return {'rate': rate, 'channels': channels, 'frames': frames, 'starts': starts,
            'clipped_windows': sum(clipped), 'spectra': spectra, 'sha256': _hash(path)}


def compare(on_path, off_path, *, n=8192, windows=4, channel=0, low=1000,
            high=50000, min_delta_db=12.0, min_amplitude_fs=0.001, relative_floor_db=-35.0):
    """Screen peaks persistent in ON windows and elevated over every OFF window.

    This is a conservative screening rule, not a significance test or proof of
    signal origin. It assumes fixed analog gain/geometry and matched settings.
    """
    if n < 32 or n > 65536 or n & (n - 1) or not 2 <= windows <= 32:
        raise ValueError('Invalid FFT size or window count')
    if not all(math.isfinite(x) for x in (low, high, min_delta_db, min_amplitude_fs, relative_floor_db)):
        raise ValueError('Nonfinite parameter')
    if not 0 < low < high or not 0 < min_delta_db <= 120 or not 0 < min_amplitude_fs <= 1 or not -120 <= relative_floor_db <= 0:
        raise ValueError('Invalid band or screening thresholds')
    on = _capture(on_path, n, windows, channel, low, high)
    off = _capture(off_path, n, windows, channel, low, high)
    if (on['rate'], on['channels']) != (off['rate'], off['channels']):
        raise ValueError('ON/OFF sample rate and channel layout must match')
    rate = on['rate']; step = rate / n
    # Leave two neighboring bins available at both edges.
    first = max(3, math.ceil(low / step)); last = min(n // 2 - 3, math.floor(high / step))
    if first > last:
        raise ValueError('Analysis band too narrow for FFT resolution')
    med = [statistics.median(s[i] for s in on['spectra']) for i in range(n // 2 + 1)]
    peak = max(med[first:last + 1]); floor = max(min_amplitude_fs, peak * 10 ** (relative_floor_db / 20))
    indices = [i for i in range(first, last + 1) if med[i] >= floor and med[i] > med[i-1] and med[i] >= med[i+1]]
    # Collapse adjacent candidates within the comparison neighborhood.
    picked = []
    for i in sorted(indices, key=lambda x: (-med[x], x)):
        if all(abs(i-j) > 4 for j in picked):
            picked.append(i)
    rows = []
    clipped = bool(on['clipped_windows'] or off['clipped_windows'])
    for i in sorted(picked):
        # Max of nearby bins tolerates modest drift; identical bandwidth in both captures.
        a = [max(s[i-2:i+3]) for s in on['spectra']]
        b = [max(s[i-2:i+3]) for s in off['spectra']]
        denominator = max(max(b), 1 / 32768)  # one PCM count; never report infinite dB
        delta = 20 * math.log10(max(min(a), 1e-300) / denominator)
        passed = min(a) >= floor and delta >= min_delta_db and not clipped
        rows.append({'frequency_bin_hz': i * step, 'comparison_halfwidth_hz': 2 * step,
                     'on_min_bin_amplitude_fs': min(a), 'on_median_bin_amplitude_fs': statistics.median(a),
                     'off_max_bin_amplitude_fs': max(b), 'on_min_vs_off_max_db': delta,
                     'status': 'ELEVATED_CANDIDATE' if passed else 'NOT_ESTABLISHED'})
    for row in rows:
        f = row['frequency_bin_hz']
        row['possible_harmonics_of_hz'] = [r['frequency_bin_hz'] for r in rows
            if r['status'] == 'ELEVATED_CANDIDATE' and r['frequency_bin_hz'] < f
            and 2 <= round(f/r['frequency_bin_hz']) <= 20
            and abs(f-round(f/r['frequency_bin_hz'])*r['frequency_bin_hz']) <= (round(f/r['frequency_bin_hz'])+1)*step/2]
    for c in (on, off):
        del c['spectra']
    return {'schema': 'mdrs-tx-baseline/v1', 'status': 'CLIPPED_NOT_INTERPRETABLE' if clipped else 'SCREENED',
            'on': on, 'off': off, 'channel': channel, 'fft_samples': n, 'bin_width_hz': step,
            'band_hz': [low, high], 'thresholds': {'min_delta_db': min_delta_db,
            'min_amplitude_fs': min_amplitude_fs, 'relative_floor_db': relative_floor_db},
            'peaks': rows, 'elevated_count': sum(r['status'] == 'ELEVATED_CANDIDATE' for r in rows),
            'limitations': 'Uncalibrated PCM bin amplitude, not coil voltage. Gain, geometry, anti-aliasing and recording state must be verified externally. Nonoverlapping windows are not independent physical trials. Elevated peaks can be harmonics, interference or artifacts; no RX, Multi-IQ or detection-performance claim.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('on'); p.add_argument('off'); p.add_argument('--n', type=int, default=8192)
    p.add_argument('--windows', type=int, default=4); p.add_argument('--channel', type=int, default=0)
    p.add_argument('--low', type=float, default=1000); p.add_argument('--high', type=float, default=50000)
    p.add_argument('--min-delta-db', type=float, default=12); p.add_argument('--min-amplitude-fs', type=float, default=.001)
    p.add_argument('--relative-floor-db', type=float, default=-35)
    args = vars(p.parse_args()); on = args.pop('on'); off = args.pop('off')
    try:
        print(json.dumps(compare(on, off, **args), indent=2, allow_nan=False))
    except (ValueError, OSError, EOFError, wave.Error) as e:
        p.error(str(e))


if __name__ == '__main__':
    main()
