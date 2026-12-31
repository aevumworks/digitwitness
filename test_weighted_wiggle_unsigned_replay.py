import hashlib,json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent
class UnsignedWiggleTests(unittest.TestCase):
    def test_reviewed_factor_controls(self):
        for suffix,pin in (
                ("3108","796e84f1248858fb315345ecf2a7b4f3e5c291ee48de3d2ee6d53ead2ca251c7"),
                ("3112","65a59c40671c4b1d7af8ac3bee80319e488128ae4dbac469a7bfaec243135016")):
            raw=(ROOT/f"weighted-wiggle-unsigned-{suffix}-observed.json").read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            report=json.loads(raw);counts=report["counts"]
            self.assertEqual(sum(r["charts"] for r in counts.values()),270)
            for dtype in ("uint8","uint32","uint64"):
                self.assertEqual(counts[dtype+"/native"]["wrong"],16)
                self.assertEqual(counts[dtype+"/inverse-only"]["wrong"],15)
                self.assertEqual(counts[dtype+"/signed-delta-only"]["wrong"],15)
                self.assertEqual(counts[dtype+"/both-factors"]["wrong"],0)
                self.assertEqual(counts[dtype+"/native-float"]["wrong"],0)
            self.assertEqual(counts["uint64/native"]["thickness_wrong"],14)
            self.assertEqual(counts["uint64/inverse-only"]["thickness_wrong"],14)
            self.assertEqual(counts["uint64/both-factors"]["thickness_wrong"],0)
