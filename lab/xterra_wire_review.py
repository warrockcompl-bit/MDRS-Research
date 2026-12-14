#!/usr/bin/env python3
"""Offline review of a dedicated little-endian USBPcap PCAPNG session.
No device access, replay, raw payload export, or interpretation of command semantics.
"""
import argparse
import binascii
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct

LIMIT = 128 * 1024 * 1024

def decode_cobs(data):
    if not data or 0 in data:
        raise ValueError("Invalid COBS body")
    out = bytearray()
    i = 0
    while i < len(data):
        code = data[i]
        i += 1
        end = i + code - 1
        if end > len(data):
            raise ValueError("Truncated COBS run")
        out.extend(data[i:end])
        i = end
        if code != 255 and i < len(data):
            out.append(0)
    return bytes(out)

def check_frame(encoded):
    data = decode_cobs(encoded)
    if len(data) < 4 or len(data) != data[0] + 4:
        raise ValueError("Logical frame length mismatch")
    if binascii.crc_hqx(data[:-2], 0x1D0F) != int.from_bytes(data[-2:], "big"):
        raise ValueError("Logical frame CRC mismatch")
    return data

def timestamp_units(body):
    """IDB timestamp resolution; constant offset cancels in elapsed times."""
    units = 1_000_000
    seen = False
    pos = 8
    while pos < len(body):
        if len(body) - pos < 4:
            raise ValueError("Short IDB option")
        code, size = struct.unpack_from("<HH", body, pos)
        pos += 4
        end = pos + ((size + 3) & ~3)
        if end > len(body):
            raise ValueError("Truncated IDB option")
        if code == 0:
            if size or end != len(body):
                raise ValueError("Invalid IDB option terminator")
            break
        if code == 9:
            if seen or size != 1:
                raise ValueError("Invalid timestamp resolution")
            seen = True
            value = body[pos]
            units = 2 ** (value & 127) if value & 128 else 10 ** value
        pos = end
    return units


class ReportStream:
    """One direction of the observed 64-byte HID byte stream.

    Commit state only if the entire report is valid. Caller must reset after
    discontinuity; a rejected report does not imply a recoverable stream.
    """
    def __init__(self):
        self._partial = b''

    def reset(self):
        self._partial = b''

    @property
    def incomplete(self):
        return bool(self._partial)

    def feed(self, report):
        if not isinstance(report, bytes) or len(report) != 64:
            raise ValueError('Expected 64-byte wire report')
        buf = bytearray(self._partial)
        frames = []
        for byte in report:
            if byte:
                buf.append(byte)
                # One-byte length permits 259 decoded bytes; COBS may add two.
                if len(buf) > 261:
                    raise ValueError('Overlong logical frame')
            elif buf:
                frames.append(check_frame(bytes(buf)))
                buf.clear()
        self._partial = bytes(buf)
        return tuple(frames)


def review(raw, *, frame_sink=None, timing_sink=None, report_sink=None):
    if not raw or len(raw) > LIMIT:
        raise ValueError("Invalid capture size")
    pos = 0
    section = False
    interface = False
    scope = None
    descriptor = None
    pending = {}
    buffers = {1: ReportStream(), 129: ReportStream()}
    reports = Counter()
    types = Counter()
    logical = Counter()
    messages = Counter()
    packet_count = 0
    frames = [] if frame_sink is not None else None
    ticks = [] if timing_sink is not None else None
    captured_reports = [] if report_sink is not None else None
    units = None
    # Require the dedicated capture to contain a single address and verified
    # device descriptor. Do not mix streams from multiple devices or sections.
    while pos < len(raw):
        if len(raw) - pos < 12:
            raise ValueError("Short PCAPNG block")
        kind, length = struct.unpack_from("<II", raw, pos)
        if length < 12 or length % 4 or pos + length > len(raw):
            raise ValueError("Invalid block length")
        if struct.unpack_from("<I", raw, pos + length - 4)[0] != length:
            raise ValueError("PCAPNG block trailer mismatch")
        body = raw[pos+8:pos+length-4]
        pos += length
        if kind == 0x0A0D0D0A:
            if section or len(body) < 16 or body[:4] != b"\x4d\x3c\x2b\x1a":
                raise ValueError("Unsupported section")
            section = True
        elif kind == 1:
            if not section or interface or len(body) < 8 or struct.unpack_from("<H",body)[0] != 249:
                raise ValueError("Expected one USBPcap interface")
            interface = True
            if ticks is not None:
                units = timestamp_units(body)
        elif kind == 6:
            if not interface or len(body) < 20:
                raise ValueError("Missing interface or short packet")
            idx, hi, lo, cap, original = struct.unpack_from("<IIIII",body)
            if idx != 0 or cap != original or cap < 27 or 20 + cap > len(body):
                raise ValueError("Truncated or foreign interface packet")
            pkt = body[20:20+cap]
            header, irp, status, _, info, bus, dev, ep, transfer, size = struct.unpack_from("<HQIHBHHBBI",pkt)
            if header < 27 or header > cap or cap-header != size or status or info not in (0,1):
                raise ValueError("Invalid USBPcap record")
            if scope is None:
                scope = (bus,dev)
            if scope != (bus,dev) or not 1 <= dev <= 127:
                raise ValueError("Multiple or invalid USB addresses")
            packet_count += 1
            if ticks is not None:
                tick = (hi << 32) | lo
                if ticks and tick < ticks[-1]:
                    raise ValueError("Nonmonotonic capture timestamps")
                ticks.append(tick)
            data = pkt[header:]
            if transfer == 2:
                if header != 28:
                    raise ValueError("Unexpected control header")
                stage = pkt[27]
                if info == 0 and stage == 0 and size == 8:
                    if irp in pending:
                        raise ValueError("Overlapping control request")
                    pending[irp] = data
                elif info == 1 and stage == 3:
                    setup = pending.pop(irp, None)
                    if setup is None:
                        raise ValueError("Unmatched control completion")
                    if setup[:4] == b"\x80\x06\x00\x01" and len(data) == 18 and data[:2] == b"\x12\x01":
                        ident = struct.unpack_from("<HH",data,8)
                        if ident != (0x1C6E,0x1320) or descriptor is not None:
                            raise ValueError("Unexpected or repeated device descriptor")
                        descriptor = ident
                else:
                    raise ValueError("Unsupported control stage")
            elif transfer == 1:
                if ep not in buffers or header != 27:
                    raise ValueError("Unexpected interrupt endpoint")
                if size:
                    if descriptor is None or size != 64 or info != (ep >> 7):
                        raise ValueError("Unexpected HID data")
                    reports[ep] += 1
                    if captured_reports is not None:
                        captured_reports.append((packet_count, ep, data))
                    for decoded in buffers[ep].feed(data):
                        logical[ep] += 1
                        types[ep,decoded[1]] += 1
                        messages[ep,decoded] += 1
                        if frames is not None:
                            frames.append((packet_count, ep, decoded))
            else:
                raise ValueError("Unsupported transfer")
        else:
            raise ValueError("Unsupported PCAPNG block")
    if not descriptor or not reports or pending or any(b.incomplete for b in buffers.values()):
        raise ValueError("Incomplete session")
    if ticks is not None:
        timing_sink(units, tuple(t - ticks[0] for t in ticks))
    if frames is not None:
        for frame in frames:
            frame_sink(*frame)
    if captured_reports is not None:
        for report in captured_reports:
            report_sink(*report)
    return {"schema":1,"capture_sha256":hashlib.sha256(raw).hexdigest(),
            "capture_bytes":len(raw),"usb_packets":packet_count,
            "bus":scope[0],"address":scope[1],"vid":"1C6E","pid":"1320",
            "hid_reports_out":reports[1],"hid_reports_in":reports[129],
            "logical_frames_out":logical[1],"logical_frames_in":logical[129],
            "crc_valid_frames":sum(logical.values()),
            "repeated_frame_multiplicities":sorted(n for n in messages.values() if n>1),
            "header_type_counts":[{"endpoint":e,"type_byte":f"{t:02X}","count":n}
                                  for (e,t),n in sorted(types.items())],
            "raw_payload_exported":False,"native_command_io":False,
            "command_semantics_verified":False}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture",type=Path)
    args = parser.parse_args()
    with args.capture.open("rb") as f:
        raw = f.read(LIMIT+1)
    print(json.dumps(review(raw), indent=2))

if __name__ == "__main__":
    main()
