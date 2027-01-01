import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from exact_epoch_projection import epoch_decimal,project
ROOT=Path(__file__).resolve().parent
class TestEpochProjection(unittest.TestCase):
    def test_exact_signed_ticks(self):
        self.assertEqual(epoch_decimal(-1,"us"),"-0.000001")
        self.assertEqual(epoch_decimal(253402300799999999,"us"),"253402300799.999999")
        self.assertEqual(epoch_decimal(-1,"day"),"-86400")
        self.assertIsNone(epoch_decimal(None,"ns"))
        with self.assertRaises(ValueError):epoch_decimal(1<<63,"ns")
        with self.assertRaises(ValueError):epoch_decimal(True,"ms")
    def test_roster(self):
        expected=project([("A",-1),("B",0),("C",None),("D",1)],"ns")
        self.assertEqual(expected["nonnegative_ids"],["B","D"])
        self.assertEqual(expected["rows"][0],("A","-0.000000001"))
        with self.assertRaises(ValueError):project([("A",1),("A",2)],"us")
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"raw.csv";p.write_text("id,ticks\nold,-1\nfuture,253402300799999999\nmissing,\n",encoding="utf-8")
            result=subprocess.run([sys.executable,"-S","-B",str(ROOT/"exact_epoch_projection.py"),str(p),"--unit","us"],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(result.stdout)["rows"],[["old","-0.000001"],["future","253402300799.999999"],["missing",None]])
    def test_observed(self):
        raw=(ROOT/"polars-epoch-observed.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"35fabf615b0f62b91f2f5d97628e4dc9b81b600161e0bdfff1160e73e691d324")
        rows=json.loads(raw);self.assertEqual(len(rows),8)
        self.assertTrue(all(r["candidate_matches"] for r in rows))
        self.assertEqual(sum(len(r.get("native_null_for_value",[])) for r in rows),16)
        self.assertEqual(sum(len(r.get("native_wrong_float",[])) for r in rows),12)
        self.assertEqual(sum(r["status"]=="error" for r in rows),2)
