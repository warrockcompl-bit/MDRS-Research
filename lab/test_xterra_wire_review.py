import binascii
import struct
import unittest
from xterra_wire_review import decode_cobs, check_frame, review

def encode(raw):
    out = bytearray()
    for part in raw.split(b'\0'):
        while len(part) >= 254:
            out += b'\xff' + part[:254]
            part = part[254:]
        out += bytes([len(part)+1]) + part
    return bytes(out)

def framed(body):
    return encode(body + binascii.crc_hqx(body,0x1D0F).to_bytes(2,'big'))

def block(kind, body):
    body += b'\0' * (-len(body)%4)
    n = len(body)+12
    return struct.pack('<II',kind,n)+body+struct.pack('<I',n)

def packet(data, ep, transfer, info, irp=1, dev=2, stage=None, status=0):
    extra = b'' if stage is None else bytes([stage])
    p=struct.pack('<HQIHBHHBBI',27+len(extra),irp,status,0,info,2,dev,ep,transfer,len(data))+extra+data
    return block(6,struct.pack('<IIIII',0,0,0,len(p),len(p))+p)

def prefix():
    return (block(0x0A0D0D0A,struct.pack('<IHHq',0x1A2B3C4D,1,0,-1))
        + block(1,struct.pack('<HHI',249,0,65535))
        + packet(bytes.fromhex('8006000100001200'),128,2,0,stage=0)
        + packet(bytes.fromhex('12010002000000406e1c2013000201020301'),128,2,1,stage=3))

class WireTests(unittest.TestCase):
    def test_roundtrip(self):
        for raw in [b'\0',b'\0\0',b'ab\0cd',b'a'*254,b'a'*255,b'a'*254+b'\0x']:
            self.assertEqual(decode_cobs(encode(raw)),raw)
    def test_invalid_cobs(self):
        for raw in [b'',b'\x02',b'\x01\0']:
            with self.assertRaises(ValueError): decode_cobs(raw)
    def test_crc(self):
        raw=b'\x03\xff\x02\0\x01'
        self.assertEqual(check_frame(framed(raw))[:-2],raw)
    def test_bad_crc(self):
        with self.assertRaises(ValueError):check_frame(encode(b'\x03\xff\x02\0\x01\x00\x00'))
    def test_bad_length(self):
        with self.assertRaises(ValueError):check_frame(framed(b'\x04\xff\x02\0\x01'))
    def test_split_frames(self):
        raw=bytes([70,255])+b'\x11'*70
        enc=framed(raw)+b'\0'
        cap=prefix()+packet(enc[:64],129,1,1)+packet(enc[64:].ljust(64,b'\0'),129,1,1)
        self.assertEqual(review(cap)['logical_frames_in'],1)
    def test_many_and_padding(self):
        enc=framed(b'\x03\xff\x02\0\x01')+b'\0'
        cap=prefix()+packet((enc*3).ljust(64,b'\0'),1,1,0)
        r=review(cap)
        self.assertEqual(r['logical_frames_out'],3)
        self.assertEqual(r['repeated_frame_multiplicities'],[3])
    def test_foreign_address(self):
        with self.assertRaises(ValueError):review(prefix()+packet(b'\0'*64,1,1,0,dev=3))
    def test_incomplete_stream(self):
        with self.assertRaises(ValueError):review(prefix()+packet(b'\x01'*64,1,1,0))
    def test_truncated_block(self):
        with self.assertRaises(ValueError):review(prefix()[:-1])
    def test_device_error(self):
        with self.assertRaises(ValueError):review(prefix()+packet(b'\0'*64,1,1,0,status=1))
    def test_wrong_direction(self):
        with self.assertRaises(ValueError):review(prefix()+packet(b'\0'*64,1,1,1))
    def test_no_descriptor(self):
        with self.assertRaises(ValueError):review(prefix()[:48]+packet(b'\0'*64,1,1,0))
    def test_repeated_descriptor(self):
        with self.assertRaises(ValueError):review(prefix()+prefix())
if __name__=='__main__':unittest.main()
