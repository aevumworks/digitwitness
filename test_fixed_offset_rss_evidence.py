import hashlib,json,unittest
from pathlib import Path
class TestOffsetRSS(unittest.TestCase):
    def test_observed(self):
        raw=Path(__file__).with_name("fixed-offset-rss-observed.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"36846d183fc6a6ea039d85946e8da0273eec9fa743103a92eb8cb1281b3f094b")
        rows=json.loads(raw)
        self.assertEqual(len(rows),12)
        self.assertEqual({(r["arrow"],r["mode"],r["repeat"]) for r in rows},
                         {(v,m,i) for v in ("25.0.1","27.0.0") for m in ("native","list","stream") for i in range(2)})
        for r in rows:
            self.assertEqual(r["values"],1000000)
            self.assertEqual(r["sha256"],"c52cda56d5397202fe04e18f68bfb1d2cf8e0ee35bf21e2866df56f44a3514b9")
        for v in ("25.0.1","27.0.0"):
            for i in range(2):
                data={r["mode"]:r for r in rows if r["arrow"]==v and r["repeat"]==i}
                delta={k:r["rss_after_kib"]-r["rss_before_kib"] for k,r in data.items()}
                self.assertGreater(delta["native"],delta["list"])
                self.assertGreater(delta["list"],delta["stream"])
