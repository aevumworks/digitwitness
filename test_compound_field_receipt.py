import hashlib,json,subprocess,sys,tempfile,unittest
from copy import deepcopy
from pathlib import Path
from compound_field_receipt import expected,review

class CompoundFieldTests(unittest.TestCase):
    def setUp(self):
        self.plan={"before":[{"id":i,"pos":{"x":i+10,"y":i+20},"tag":100+i} for i in range(3)],
                   "field":"pos","start":1,"replacement":[{"x":70,"y":80}]}
        self.after=expected(self.plan)[0]
    def test_exact_and_producer_status_are_distinct(self):
        self.assertTrue(review(self.plan,{"producer_completed":True,"after":self.after})["matched"])
        r=review(self.plan,{"producer_completed":False,"after":self.after})
        self.assertTrue(r["after_matches"]);self.assertFalse(r["matched"])
        self.assertEqual(self.plan["before"][1]["pos"],{"x":11,"y":21})
    def test_guard_and_target_are_separate(self):
        bad=deepcopy(self.after);bad[1]["id"]=-1;bad[0]["pos"]["y"]=77;bad[1]["pos"]["x"]=0
        r=review(self.plan,{"producer_completed":True,"after":bad})
        self.assertEqual(r["wrong_fields"],[{"row":0,"fields":["pos","y"]},{"row":1,"fields":["id"]},{"row":1,"fields":["pos","x"]}])
        self.assertEqual(r["guard_differences"],r["wrong_fields"][:2]);self.assertFalse(r["matched"])
        self.assertFalse(review(self.plan,{"producer_completed":True,"after":self.after[:-1]})["row_count_matches"])
    def test_reject_missing_shape_and_noninteger(self):
        for replacement in ([{"x":True,"y":2}],[{"x":1}],[{"x":1,"y":2**63}]):
            with self.assertRaises(ValueError):expected({**self.plan,"replacement":replacement})
        with self.assertRaises(ValueError):expected({**self.plan,"field":"id"})
        with self.assertRaises(ValueError):expected({**self.plan,"start":3})
    def test_cli_pins_input_and_preserves_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/"原始 plan.json";a=Path(folder)/"result.json"
            p.write_text(json.dumps(self.plan),encoding="utf8");pin=hashlib.sha256(p.read_bytes()).hexdigest()
            for completed,digest,code in ((True,pin,0),(False,pin,1),(True,"0"*64,2)):
                a.write_text(json.dumps({"producer_completed":completed,"after":self.after}),encoding="utf8")
                before=(p.read_bytes(),a.read_bytes())
                r=subprocess.run([sys.executable,"-S","-B","compound_field_receipt.py",str(p),str(a),"--plan-sha256",digest],capture_output=True)
                self.assertEqual(r.returncode,code,r.stderr)
                self.assertEqual(before,(p.read_bytes(),a.read_bytes()))
