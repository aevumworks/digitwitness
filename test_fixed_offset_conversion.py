import datetime as dt,hashlib,json,unittest
from pathlib import Path
from fixed_offset_conversion import zone

class TestFixedOffset(unittest.TestCase):
    def test_zone(self):
        self.assertIs(zone("+01:00"),zone("+01:00"))
        self.assertEqual(zone("-03:30").utcoffset(None),dt.timedelta(minutes=-210))
        for name in ("UTC","Asia/Shanghai","+24:00","+01:60","+1:00",None):
            with self.subTest(name=name),self.assertRaises(ValueError):zone(name)
    def test_observed(self):
        raw=Path(__file__).with_name("fixed-offset-memory-observed.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"510ebddcd6789c424ef322cc8d1710f5b6f6254c4619f6c1fb738b003a2f97cf")
        rows=json.loads(raw)
        self.assertEqual(len(rows),14)
        self.assertEqual({r["version"] for r in rows},{"25.0.1","27.0.0"})
        for r in rows:
            if r["mode"]=="native" and r["zone"]!="UTC":
                self.assertGreater(r["block_delta"],24000)
            else:self.assertLess(abs(r["block_delta"]),1500)
