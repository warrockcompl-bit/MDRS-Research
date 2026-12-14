import binascii
import unittest
from radio_chronology import audit, cobs, decode, independent_checks, parse_event, summarize


class ChronologyTests(unittest.TestCase):
    def test_repeat_after_response(self):
        events=[(1,'put',0,1024),(2,'ack',1024,0),(4,'put',0,1024),(5,'ack',1024,0),(7,'put',1024,0),(8,'ack',0,0)]
        s=summarize(events,[3],[6]); self.assertEqual(s['repeat_categories'],{'same_end_response_after_previous_put':1})
        self.assertEqual(s['intervening_short_exchange_shapes'],{'same_end_response_after_previous_put:query=1:reply=0':1})
        self.assertEqual(s['repeat_offset_runs_with_query'],1)
        self.assertEqual(s['terminal'][0]['following_response_offset'],0)
        self.assertEqual(independent_checks(events,s,[3],[6])['repeat_intervals'],1)

    def test_repeat_before_response(self):
        events=[(1,'put',0,1024),(3,'put',0,1024),(4,'ack',1024,0),(5,'ack',1024,0),(6,'put',1024,0),(7,'ack',0,0)]
        s=summarize(events,[2],[])
        self.assertEqual(s['repeat_categories'],{'no_preceding_same_end_response':1})
        self.assertEqual(s['response_candidate_counts'],{'first_response_after_terminal_put':1,'multiple_since_previous_same_end_response':1,'none_since_previous_same_end_response':1})
        independent_checks(events,s,[2],[])

    def test_older_response_does_not_count_as_between(self):
        events=[(1,'put',0,1024),(2,'ack',1024,0),(3,'put',0,1024),(4,'put',0,1024),(5,'ack',1024,0),(6,'put',1024,0),(7,'ack',0,0)]
        s=summarize(events)
        self.assertEqual(s['repeat_categories'],{'same_end_response_after_previous_put':1,'same_end_response_only_before_previous_put':1})
        independent_checks(events,s,[],[])

    def test_distinct_terminal_shapes(self):
        e=[(1,'put',0,1024),(2,'ack',1024,0),(3,'put',1024,0),(4,'ack',1024,0),(5,'ack',0,0)]
        s=summarize(e)
        self.assertEqual(s['terminal'][0]['following_response_offset'],1024)
        self.assertEqual(s['response_candidate_counts']['other_zero_offset'],1)
        independent_checks(e,s,[],[])

    def test_invalid_coherent_response_summary_rejected(self):
        e=[(1,'put',0,1024),(2,'put',0,1024),(3,'ack',1024,0),(4,'put',1024,0),(5,'ack',0,0)]
        s=summarize(e);s['repeat_categories']={'same_end_response_after_previous_put':1}
        with self.assertRaisesRegex(ValueError,'independent repeat categories'):independent_checks(e,s,[],[])

    def test_invalid_file_shape_rejected(self):
        msg=bytes.fromhex('f411ff42004e2b49000000000010')
        with self.assertRaisesRegex(ValueError,'put length'):parse_event(0,1,msg)
        with self.assertRaisesRegex(ValueError,'response identity'):parse_event(0,129,bytes.fromhex('f421ff82004e2b49000000000001'))

    def test_invalid_cobs_rejected(self):
        for b in (b'\x00',b'\x03\x01'):
            with self.subTest(b=b),self.assertRaisesRegex(ValueError,'invalid COBS'):cobs(b)

    def test_crc_and_length_validation(self):
        # A one-byte length with a two-byte logical message, CRC verified on raw data.
        raw=b'\x01\xff\x01';raw+=binascii.crc_hqx(raw,0x1d0f).to_bytes(2,'big')
        self.assertNotIn(0,raw)
        self.assertEqual(decode(bytes([len(raw)+1])+raw),(b'\xff\x01',1))
        bad=bytearray(raw);bad[-1]^=1
        with self.assertRaisesRegex(ValueError,'CRC'):decode(bytes([len(bad)+1])+bad)

    def test_unknown_capture_rejected(self):
        with self.assertRaisesRegex(ValueError,'capture digest'):audit(b'fake')


if __name__=='__main__':unittest.main()
