import unittest
import struct
from xterra_update_capture import decode_message, reassemble, review, digest
from test_xterra_wire_review import framed, packet, prefix, encode


def descriptor(pid, dev=2):
    return (packet(bytes.fromhex('8006000100001200'),128,2,0,stage=0,dev=dev)
        + packet(bytes.fromhex('12010002000000406e1c')+struct.pack('<H',pid)+bytes.fromhex('000201020301'),128,2,1,stage=3,dev=dev))


def message(body):
    n=len(body)-1
    header=bytes([n]) if n<128 else bytes([0x80 | (n>>7),n&127])
    return framed(header+body)


def hid(body, ep=1, dev=2):
    raw=message(body)+b'\0'
    return b''.join(packet(raw[i:i+64].ljust(64,b'\0'),ep,1,ep>>7,dev=dev) for i in range(0,len(raw),64))


def put(fid, payload, phase=0, offset=0):
    tag=bytes.fromhex('f411ff42004e' if phase==0 else 'ff42004e')+bytes.fromhex(fid)
    ack=bytes.fromhex('f421ff82004e' if phase==0 else 'ff82004e')+bytes.fromhex(fid)
    return hid(tag+struct.pack('>IH',offset,len(payload))+payload)+hid(ack+struct.pack('>IH',offset+len(payload),0),129)


class UpdateCapture(unittest.TestCase):
    def test_short(self):
        data=b'\xff\x02\0\x14'; self.assertEqual(decode_message(message(data)),(data,1))
    def test_extended(self):
        data=b'\xff\x42\0'+bytes(range(256))*4; self.assertEqual(decode_message(message(data)),(data,2))
    def test_invalid_crc(self):
        with self.assertRaises(ValueError): decode_message(encode(b'\x03\xff\x02\0\x14\0\0'))
    def test_noncanonical(self):
        with self.assertRaises(ValueError): decode_message(framed(b'\x80\x03\xff\x02\0\x14'))
    def test_truncated_length(self):
        with self.assertRaises(ValueError): decode_message(framed(b'\x88\x0d\xff\x02\0\x14'))
    def test_reassemble(self):
        self.assertEqual(reassemble([(2,b'cd'),(0,b'ab'),(0,b'ab'),(4,b'')]),(b'abcd',2,1,1))
    def test_gap_overlap_conflict(self):
        for rows in [[(2,b'a')],[(0,b'ab'),(1,b'c')],[(0,b'a'),(0,b'b')]]:
            with self.subTest(rows=rows), self.assertRaises(ValueError): reassemble(rows)
    def fixture(self):
        a,b,c=b'a'*1024,b'b'*32,b'c'*120
        cap=prefix()+put('2b49',a)+put('2b4a',b)+descriptor(0x1321)+put('2af8',c,1)+descriptor(0x1320)
        refs=[{'id':k,'label':k,'body_sha256':digest(v),'body_bytes':len(v)} for k,v in [('TMTRGLA1',a),('TMTRGLN1',b),('TMTRCP01',c)]]
        return cap,refs
    def test_integration(self):
        cap,refs=self.fixture(); result=review(cap,refs)
        self.assertTrue(result['all_reference_matches']); self.assertTrue(all(c['all_chunk_ends_acknowledged'] for c in result['components']))
        self.assertEqual(result['phases'][0]['extended_out'],1)
    def test_foreign_payload_ignored(self):
        cap,refs=self.fixture(); result=review(cap+packet(b'\xff'*64,1,1,0,dev=3),refs)
        self.assertTrue(result['all_reference_matches'])
    def test_conflicting_descriptor(self):
        cap,refs=self.fixture()
        with self.assertRaises(ValueError): review(cap+descriptor(0x1320),refs)
    def test_bad_capture_trailer(self):
        cap,refs=self.fixture()
        with self.assertRaises(ValueError): review(cap[:-1],refs)
    def test_reference_mismatch(self):
        cap,refs=self.fixture(); refs[0]['body_sha256']='0'*64
        self.assertFalse(review(cap,refs)['all_reference_matches'])

if __name__=='__main__':unittest.main()
