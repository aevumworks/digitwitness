import unittest
from orc_fraction_receipt import direct_unsigned, audit, fields


class OrcFractionTests(unittest.TestCase):
    def test_unsigned_direct_and_short_repeat(self):
        self.assertEqual(direct_unsigned(bytes.fromhex("4e002f"),1),(1,0,0))
        self.assertEqual(direct_unsigned(bytes.fromhex("7e00ffffffffffffffdf"),1),(1,1,1))
        # 3 repeated values, 1-byte width; encoded 1 nanosecond as 8.
        self.assertEqual(direct_unsigned(bytes.fromhex("0008"),3),(3,0,0))
        # 3 repeats of an invalid fraction, no trailing-zero compression.
        self.assertEqual(direct_unsigned(bytes.fromhex("3800000001dcd65000"),3),(3,3,1))
        self.assertEqual(direct_unsigned(bytes.fromhex("00084e002f"),4),(4,0,0))

    def test_fail_closed(self):
        for payload,n in ((b"",1),(b"\x80",1),(b"\xc0",1),(b"\x4e",1),(b"\x4e\x00",1),(b"\x00\x08",2),(b"\x00\x08",4)):
            with self.subTest(payload=payload,n=n), self.assertRaises(ValueError):
                direct_unsigned(payload,n)
        for raw in (b"",b"ORC\x00",b"ORC\x01\x00\x02"):
            with self.assertRaises(ValueError):
                audit(raw)
        with self.assertRaises(ValueError):
            fields(b"\x08\x80")
