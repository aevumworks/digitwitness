import hashlib,json,unittest
from pathlib import Path
from try_visual_chart_review import replay
class TryVisualChartTests(unittest.TestCase):
    def test_actual_capture_replay(self):
        p=Path(__file__).parent/"visual-chart-trial-observed.json"
        raw=p.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"bfe0cf2a78b836deae1b48e09941e2b552f525b775918412d43e4fcbc040f89a")
        d=json.loads(raw);self.assertEqual(replay(),d)
        self.assertEqual(d["native_draws_this_run"],0)
        self.assertTrue(d["captures_unchanged"])
        self.assertEqual([x["exit"] for x in d["rows"]],[0,1,1,1,1,0,1,2,2,2]*2)
        for r in d["rows"]:
            if r["case"].startswith("only-"):self.assertEqual(r["bad_ids"],[r["case"][5:]])
