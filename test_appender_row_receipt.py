import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from appender_row_receipt import review
ROOT=Path(__file__).resolve().parent
PLAN=[[1,25],[2,75]]
class AppenderRowTest(unittest.TestCase):
    def test_native_captured_same_totals(self):
        r=json.loads((ROOT/"duckdb-appender-observed.json").read_text())
        self.assertEqual(r["duckdb"],"v2.0.1")
        self.assertEqual([x["case"] for x in r["cases"]],["default_control","default_collision","explicit_control","explicit_collision","case_collision"])
        found=[review(PLAN,x["rows"]) for x in r["cases"]]
        self.assertTrue(all(x["all_calls_success"] for x in r["cases"]))
        self.assertTrue(all(x["count_equal"] and x["sum_equal"] for x in found))
        self.assertEqual([x["match"] for x in found],[True,False,True,False,False])
        self.assertEqual([x["changed_ids"] for x in found],[[],[1,2],[],[1,2],[1,2]])
    def test_missing_duplicate_and_order(self):
        self.assertTrue(review(PLAN,list(reversed(PLAN)))["match"])
        a=review(PLAN,[[1,25],[1,75]])
        self.assertEqual(a["duplicate_ids"],[1]);self.assertEqual(a["missing"],[2]);self.assertFalse(a["match"])
        with self.assertRaises(ValueError):review([[1,1],[1,2]],PLAN)
        with self.assertRaises(ValueError):review(PLAN,[[True,25],[2,75]])
    def test_cli_pin(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"plan.json";o=Path(td)/"actual.json"
            p.write_text(json.dumps(PLAN),encoding="utf8");pin=hashlib.sha256(p.read_bytes()).hexdigest()
            for rows,code in [(PLAN,0),([[1,75],[2,25]],1),([[1]],2)]:
                o.write_text(json.dumps(rows),encoding="utf8");before=o.read_bytes()
                for approval,expected in ((pin,code),("0"*64,2)):
                    r=subprocess.run([sys.executable,"-S","-B",str(ROOT/"appender_row_receipt.py"),str(p),str(o),"--require-plan-sha256",approval],capture_output=True,timeout=5)
                    self.assertEqual(r.returncode,expected,r.stderr);self.assertEqual(o.read_bytes(),before)
