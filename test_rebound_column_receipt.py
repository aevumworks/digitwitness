import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from rebound_column_receipt import expected,review
ROOT=Path(__file__).resolve().parent
PINS={
 "rebound-column-210-observed.json":"58ff246797dc1b2daad57546c089e1b069a370c8c9e8c4c80d02588c6e93e561",
 "rebound-column-220-observed.json":"0ccd9fe060355b5e51eda51da9112dd9d1e31c3a69f808b6abbc5341d8b3a410",
}
def plan():
    return dict(orders=[{"id":1,"status":7},{"id":2,"status":2}],
                notes=[1,2],shipments=[{"id":1,"status":2},{"id":2,"status":7}],
                wanted=[{"id":1,"expected":7},{"id":2,"expected":7}])

class ReboundColumnTests(unittest.TestCase):
    def test_same_count_wrong_identity(self):
        p=plan();self.assertEqual(expected(p),[[2,7,7]])
        self.assertTrue(review(p,[[2,7,7]])["matched"])
        r=review(p,[[1,2,7]])
        self.assertFalse(r["matched"]);self.assertEqual(r["unexpected_rows"],[[1,2,7]])
        self.assertEqual(r["missing_rows"],[[2,7,7]])
    def test_null_and_missing_and_duplicate(self):
        p=dict(plan(),shipments=[{"id":2,"status":None}],wanted=[{"id":2,"expected":None}])
        self.assertEqual(expected(p),[])
        self.assertFalse(review(p,[[2,None,None]])["matched"])
        with self.assertRaises(ValueError):expected(dict(p,notes=[1,1]))
        with self.assertRaises(ValueError):review(plan(),[[True,7,7]])
        self.assertFalse(review(plan(),[[2,7,7],[2,7,7]])["matched"])
    def test_capture(self):
        for f,pin in PINS.items():
            raw=(ROOT/f).read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            r=json.loads(raw); c=r["counts"]
            self.assertTrue(all(v["calls"]==216 for v in c.values()))
            self.assertEqual(c["default"]["wrong"],136 if r["polars"]=="2.2.0" else 0)
            self.assertEqual(c["default"]["equal_count_wrong"],20 if r["polars"]=="2.2.0" else 0)
            self.assertEqual(c["distinct_alias"]["wrong"]+c["no_join_order"]["wrong"],0)
            for e in r["examples"]:
                self.assertEqual(expected(e["plan"]),e["expected"])
                self.assertFalse(review(e["plan"],e["observed"])["matched"])
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"计划 表.json";o=Path(d)/"实际 行.json"
            raw=json.dumps(plan()).encode();p.write_bytes(raw)
            cmd=[sys.executable,"-S","-B",str(ROOT/"rebound_column_receipt.py"),str(p),str(o),"--plan-sha256",hashlib.sha256(raw).hexdigest()]
            o.write_text(json.dumps(expected(plan())),encoding="utf8")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            o.write_text("[[1,2,7]]",encoding="utf8")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            p.write_bytes(raw+b" ")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
