#!/usr/bin/env python3
"""Offline report-level codec and corroborated version query qualification.
No device access. Raw reports are compared in memory, not exported.
"""
import argparse
import binascii
import json
from pathlib import Path
from xterra_wire_review import LIMIT, ReportStream, check_frame, review
from xterra_session_review import classify, correlate


def encode_cobs(data: bytes) -> bytes:
    """COBS with explicit final run, including after a full 254-byte run."""
    out = bytearray()
    for run in data.split(b'\0'):
        while len(run) >= 254:
            out.extend(b'\xff' + run[:254])
            run = run[254:]
        out.extend(bytes([len(run) + 1]) + run)
    return bytes(out)


def frame_reports(frame: bytes) -> tuple[bytes, ...]:
    """Encode a CRC-bearing logical frame as padded 64-byte wire reports."""
    encoded = encode_cobs(frame)
    if check_frame(encoded) != frame:
        raise ValueError('Invalid logical frame')
    wire = encoded + b'\0'
    return tuple(wire[i:i+64].ljust(64, b'\0') for i in range(0, len(wire), 64))


def version_query(route: str) -> bytes:
    """Construct only the observed selector 0003 for the two known routes."""
    if route == 'direct':
        body = b'\x03\xff\x02\x00\x03'
    elif route == 'wrapped':
        body = b'\x05\xf4\x11\xff\x02\x00\x03'
    else:
        raise ValueError('Unknown version route')
    return body + binascii.crc_hqx(body, 0x1D0F).to_bytes(2, 'big')


def tunnel_setup_queries():
    """Two exact controls from physical capture and host constructor.

    Configure the observed tunnel; their full field semantics remain unknown.
    No bootloader, firmware-transfer or settings commands.
    """
    bodies = (b'\x03\xf5\x42\x01\xa2', b'\x03\xf5\x44\x01\x00')
    return tuple(b + binascii.crc_hqx(b, 0x1D0F).to_bytes(2, 'big') for b in bodies)


def wrapped_product_query():
    """Observed first tunneled query in the official session (ProductType)."""
    b = b'\x05\xf4\x11\xff\x02\x00\x14'
    return b + binascii.crc_hqx(b, 0x1D0F).to_bytes(2, 'big')


# Captured identification/status requests, statically named in v168-v171.
PROFILE_WIDTHS = {0x14: 6, 0x23: 1, 0x6E: 1, 0x6F: 9}


def profile_query(route, selector):
    """Only observed product, hardware, model and component status reads."""
    if selector not in PROFILE_WIDTHS:
        raise ValueError('Unknown profile selector')
    if route == 'direct':
        body = b'\x03\xff\x02'
    elif route == 'wrapped':
        body = b'\x05\xf4\x11\xff\x02'
    else:
        raise ValueError('Unknown profile route')
    body += selector.to_bytes(2, 'big')
    return body + binascii.crc_hqx(body, 0x1D0F).to_bytes(2, 'big')


def profile_fields(selector, payload):
    if selector not in PROFILE_WIDTHS or len(payload) != PROFILE_WIDTHS[selector]:
        raise ValueError('Unexpected profile response')
    if selector == 0x14:
        return [int.from_bytes(payload[i:i+2], 'big') for i in range(0, 6, 2)]
    if selector in (0x23, 0x6E):
        return payload[0]
    flags = int.from_bytes(payload[1:5], 'big')
    mask = int.from_bytes(payload[5:9], 'big')
    return {'status_byte': payload[0], 'flags': flags, 'mask': mask,
            'missing_mask_bits': mask & ~flags}


def windows_output_report(wire: bytes) -> bytes:
    if not isinstance(wire, bytes) or len(wire) != 64:
        raise ValueError('Expected 64-byte wire report')
    return b'\0' + wire


def windows_input_payload(report: bytes) -> bytes:
    if not isinstance(report, bytes) or len(report) != 65 or report[0] != 0:
        raise ValueError('Expected unnumbered 65-byte Windows HID report')
    return report[1:]


class StartupReportStream:
    """Native handle may begin mid-frame; retain strict decoding after first report.

    Recover only an invalid initial prefix ending at a delimiter when the rest
    of the same report contains at least one complete CRC-valid frame and is
    otherwise valid. Never accept the discarded prefix as a message. The
    diagnostic counter records a possible initial corruption, not proof of a
    partial frame. Multi-report initial fragments are not repaired.
    """
    def __init__(self):
        self._stream = ReportStream()
        self._first = True
        self.discarded_bytes = 0

    def feed(self, report):
        if not self._first:
            return self._stream.feed(report)
        self._first = False
        try:
            return self._stream.feed(report)
        except ValueError:
            if not isinstance(report, bytes) or len(report) != 64:
                raise
            prefix, sep, suffix = report.partition(b'\0')
            if not prefix or not sep:
                raise
            try:
                check_frame(prefix)
            except ValueError:
                pass
            else:
                # A valid first frame followed by a corrupt frame is NOT
                # an initial alignment problem.
                raise
            trial = ReportStream()
            frames = trial.feed(bytes(len(prefix)+1) + suffix)
            if not frames:
                raise ValueError('No valid frame after initial fragment')
            self._stream = trial
            self.discarded_bytes = len(prefix)
            return frames


def version_fields(payload):
    """Observed five-byte response: 3 version bytes, 2-byte numeric candidate."""
    if not isinstance(payload, bytes) or len(payload) != 5:
        raise ValueError('Unexpected version response width')
    return '.'.join(map(str, payload[:3])), int.from_bytes(payload[3:], 'big')


def qualify(raw: bytes) -> dict:
    reports, decoded = [], []
    base = review(raw, report_sink=lambda *args: reports.append(args),
                  frame_sink=lambda *args: decoded.append(args))
    by_packet = {p: d for p, ep, d in reports if ep == 1}
    streams = {1: ReportStream(), 129: ReportStream()}
    recovered = []
    fragmented = {1: 0, 129: 0}
    for p, ep, data in reports:
        # Exercise the actual Windows buffer convention, without native I/O.
        for frame in streams[ep].feed(windows_input_payload(windows_output_report(data))):
            recovered.append((p, ep, frame))
        fragmented[ep] += streams[ep].incomplete
    if recovered != decoded or any(s.incomplete for s in streams.values()):
        raise ValueError('Report replay mismatch')
    messages = [classify(*item) for item in recovered]
    pairs, events, unresolved = correlate(messages)
    outbound = [m for m in messages if m.endpoint == 1]
    exact = sum(frame_reports(m.raw) == (by_packet[m.packet],) for m in outbound)
    versions = {}
    for request, response in pairs:
        if request.route not in ('direct', 'wrapped') or request.selector != 3:
            continue
        if request.route in versions:
            raise ValueError('Repeated version transaction')
        generated = version_query(request.route)
        if generated != request.raw or frame_reports(generated) != (by_packet[request.packet],):
            raise ValueError('Generated version request differs from capture')
        if len(response.payload) != 5:
            raise ValueError('Unexpected version response width')
        versions[request.route] = '.'.join(map(str, response.payload[:3]))
    return {'schema': 1, 'capture_sha256': base['capture_sha256'],
            'reports_replayed': len(reports), 'frames_replayed': len(recovered),
            'outbound_exact_reports': exact, 'outbound_frames': len(outbound),
            'reports_ending_midframe_out': fragmented[1],
            'reports_ending_midframe_in': fragmented[129],
            'matched_pairs': len(pairs), 'events': len(events), 'unresolved': len(unresolved),
            'version_queries_exact': len(versions), 'version_candidates': versions,
            'native_io': False, 'raw_payload_exported': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    args = parser.parse_args()
    with args.capture.open('rb') as f:
        print(json.dumps(qualify(f.read(LIMIT+1)), indent=2))


if __name__ == '__main__':
    main()
