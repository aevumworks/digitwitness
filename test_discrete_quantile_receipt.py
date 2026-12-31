import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from discrete_quantile_receipt import expected,review

ROOT=Path(__file__).resolve().parent
PINS={
 "discrete-quantile-144-observed.json":"7f38b3d2bc2065b0d4403e5dfa3f2f8a9b31370c1e316674c567a60152aeaff7",
 "discrete-quantile-201-observed.json":"e981cf211c3ef103799f79bce99618de8f1bc0054a3bbc9434710b06d7d41f89",
}
def plan(q="0.5",order="asc"):
    return dict(values=[1,3,7,9,None],fraction=q,order=order)

class DiscreteQuantileTests(unittest.TestCase):
    def test_rank_direction_boundary(self):
        self.assertEqual(expected(plan()),3)
        self.assertEqual(expected(plan(order="desc")),7)
        self.assertEqual(expected(plan("0","desc")),9)
        self.assertEqual(expected(plan("1","desc")),1)
        self.assertEqual(expected(plan("0.250000000000000001")),3)
        self.assertEqual(expected(dict(plan(),values=[3,3,8,None])),3)
    def test_honest_null_and_error(self):
        p=dict(plan(),values=[None])
        self.assertTrue(review(p,dict(status="ok",value=None))["matched"])
        self.assertFalse(review(p,dict(status="error",value=None))["matched"])
        self.assertFalse(review(plan(),dict(status="ok",value="3"))["matched"])
        self.assertFalse(review(plan(),dict(status="ok",value=True))["matched"])
    def test_invalid(self):
        for q in ("-0.1","1.1","1e-3","0.1234567890123456789",0.5):
            with self.subTest(q=q),self.assertRaises(ValueError):expected(plan(q))
        with self.assertRaises(ValueError):expected(dict(plan(),values=[True]))
        with self.assertRaises(ValueError):expected(plan(order="unknown"))
    def test_pinned_native_reports(self):
        for f,pin in PINS.items():
            raw=(ROOT/f).read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            r=json.loads(raw);c=r["counts"]
            self.assertEqual(sum(v["calls"] for v in c.values()),560)
            self.assertEqual(sum(v["binder_error"] for v in c.values()),140)
            self.assertEqual(sum(v["wrong"] for v in c.values()),10 if r["duckdb"]=="1.4.4" else 0)
            for e in r["examples"]+r["wrong_examples"]:
                self.assertEqual(expected(e["plan"]),e["expected"])
                self.assertFalse(review(e["plan"],e["observed"])["matched"])
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"批准 分位数.json";o=Path(d)/"实际 分位数.json"
            raw=json.dumps(plan()).encode();p.write_bytes(raw)
            cmd=[sys.executable,"-S","-B",str(ROOT/"discrete_quantile_receipt.py"),str(p),str(o),"--plan-sha256",hashlib.sha256(raw).hexdigest()]
            o.write_text(json.dumps(dict(status="ok",value=3)),encoding="utf8")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            o.write_text(json.dumps(dict(status="error",value=None)),encoding="utf8")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            p.write_bytes(raw+b" ")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
