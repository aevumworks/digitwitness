import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from boolean_mode_receipt import expected,review
ROOT=Path(__file__).resolve().parent
P={"source":[None,True,None,False],"offset":1,"length":2,"n":1,"skip_nulls":True,"min_count":2}
class BooleanModeTests(unittest.TestCase):
    def test_admission(self):
        self.assertEqual(expected(P),([],1,False))
        r=review(P,[{"mode":True,"count":1}])
        self.assertFalse(r["matched"]);self.assertTrue(r["admission_mismatch"])
        self.assertTrue(review(P,[])["matched"])
        self.assertEqual(expected({**P,"min_count":1})[0],[{"mode":True,"count":1}])
    def test_tie_and_null(self):
        p={**P,"source":[True,False,None],"offset":0,"length":3,"n":2,"min_count":2}
        self.assertEqual(expected(p)[0],[{"mode":False,"count":1},{"mode":True,"count":1}])
        self.assertEqual(expected({**p,"skip_nulls":False})[0],[])
        self.assertEqual(expected({**p,"length":0,"min_count":0})[0],[])
        with self.assertRaises(ValueError):expected({**p,"source":[1,False,None]})
    def test_native_pins(self):
        for suf,pin in (("2501","33289e7286922b35f80d7eaa2f8cbcc40751c78c98d1a347b7dd69c9cc0e5c63"),
                        ("2700","3ceda843045bccee1aa29258918c87af758474ad308b01874548a12835c7d66a")):
            raw=(ROOT/f"boolean-mode-{suf}-observed.json").read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            report=json.loads(raw)
            self.assertEqual(sum(x["calls"] for x in report["counts"].values()),23328)
            self.assertEqual(sum(x["wrong"] for x in report["counts"].values()),828)
            self.assertEqual(report["counts"]["cold-bool-slice/skip"]["eligibility_wrong"],828)
            for r in report["examples"]:
                p={"source":r["source"],"offset":r["offset"],"length":r["length"],"n":r["n"],"skip_nulls":r["skip"],"min_count":r["min_count"]}
                self.assertEqual(expected(p)[0],r["expected"])
                self.assertFalse(review(p,r["actual"])["matched"])
    def test_cli(self):
        with tempfile.TemporaryDirectory(prefix="布尔 mode ") as td:
            a,b=Path(td)/"计划.json",Path(td)/"实际.json"
            a.write_text(json.dumps(P),encoding="utf-8");pin=hashlib.sha256(a.read_bytes()).hexdigest()
            cmd=[sys.executable,"-S","-B",str(ROOT/"boolean_mode_receipt.py"),str(a),str(b),"--plan-sha256"]
            b.write_text("[]",encoding="utf-8")
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,0)
            b.write_text(json.dumps([{"mode":True,"count":1}]),encoding="utf-8")
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,1)
            self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True).returncode,2)
