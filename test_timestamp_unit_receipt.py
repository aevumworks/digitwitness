import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from timestamp_unit_receipt import analyze
from timestamp_unit_replay import rows

class UnitTests(unittest.TestCase):
    def test_exact_signed_floor_and_truncation(self):
        p=dict(source_unit="ns",target_unit="us",zone="UTC",policy="truncate",rows=rows([-1001,-1000,-999,-1,0,1,999,1000,None]))
        o=dict(unit="us",zone="UTC",rows=rows([-1,-1,0,0,0,0,0,1,None]))
        self.assertTrue(analyze(p,o)["matches"])
        p["policy"]="floor"
        self.assertEqual(analyze(p,o)["changed_ids"],["0","2","3"])
        p["policy"]="exact"
        self.assertEqual(analyze(p,o)["unrepresentable_ids"],["0","2","3","5","6"])
        o["zone"]=None;self.assertFalse(analyze(p,o)["declaration_matches"])
        o["rows"][-1]["tick"]="0";self.assertEqual(analyze(p,o)["null_changed_ids"],["8"])

    def test_int64_boundary_cli_pin_and_roster(self):
        p=dict(source_unit="ns",target_unit="us",zone=None,policy="truncate",rows=rows([-2**63,2**63-1,None]))
        o=dict(unit="us",zone=None,rows=rows([-9223372036854775,9223372036854775,None]))
        self.assertTrue(analyze(p,o)["matches"])
        with tempfile.TemporaryDirectory() as t:
            a,b=Path(t)/"plan.json",Path(t)/"observed.json"
            raw=json.dumps(p).encode();a.write_bytes(raw);b.write_text(json.dumps(o),encoding="utf8")
            pin=hashlib.sha256(raw).hexdigest()
            for digest,code in [(pin,0),("0"*64,2)]:
                cmd=[sys.executable,"-O","-S","-B",str(Path(__file__).with_name("timestamp_unit_receipt.py")),str(a),str(b),"--require-plan-sha256",digest]
                r=subprocess.run(cmd,capture_output=True,timeout=10)
                self.assertEqual(r.returncode,code,r.stderr)
            o["rows"].pop();self.assertEqual(analyze(p,o)["missing_ids"],["2"])
            o["rows"]*=2
            with self.assertRaises(ValueError):analyze(p,o)
