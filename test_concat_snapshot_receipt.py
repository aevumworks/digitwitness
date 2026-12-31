import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from concat_snapshot_receipt import expected,review
ROOT=Path(__file__).resolve().parent
PLAN={"original":[99,1,2,3,4,88],"write_indices":[4,3,2,1],
      "segments":[{"source_indices":[1,2]},{"literals":[7,8]}]}
class ConcatSnapshotTests(unittest.TestCase):
    def test_ordered_physical_indices(self):
        want,_=expected(PLAN)
        self.assertEqual(want,[99,8,7,2,1,88])
        self.assertTrue(review(PLAN,want)["matched"])
        wrong=want[:];wrong[0]=0;wrong[3]=0
        r=review(PLAN,wrong)
        self.assertEqual(r["wrong_write_indices"],[3])
        self.assertEqual(r["changed_untouched_indices"],[0])
        self.assertEqual(review(PLAN,want[:-1])["missing_items"],1)

    def test_invalid(self):
        for p in (
            {**PLAN,"write_indices":[4,4,2,1]},
            {**PLAN,"segments":[{"source_indices":[-1,2]},{"literals":[7,8]}]},
            {**PLAN,"segments":[{"literals":[1]}]},
            {**PLAN,"original":[True,1,2,3,4,88]}):
            with self.assertRaises(ValueError):expected(p)

    def test_exact_large_values(self):
        p={"original":[2**63-1,2**63-2,-1],"write_indices":[0,1],
           "segments":[{"source_indices":[1,0]}]}
        self.assertEqual(expected(p)[0],[2**63-2,2**63-1,-1])

    def test_native_pins(self):
        for suffix,pin in (("235","82f08934845e2426880da2e72d939f7d6804c4b9b88c93ee18187a9f5b8cc7ac"),
                           ("260","f5be72c28a6497067d9fabb7c709be263ea49a6e658a659ca5d4379c85937324")):
            raw=(ROOT/f"concat-snapshot-{suffix}-observed.json").read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            observed=json.loads(raw);counts=observed["counts"]
            self.assertEqual(sum(x["calls"] for x in counts.values()),1029)
            self.assertEqual(sum(x["wrong"] for x in counts.values()),270)
            self.assertEqual(sum(x["guards_changed"] for x in counts.values()),0)
            self.assertEqual(sum(x["output_identity_wrong"] for x in counts.values()),0)
            self.assertTrue(all(x["wrong"]==0 for k,x in counts.items() if k.endswith("/staged")))
            for record in observed["examples"]:
                self.assertEqual(expected(record["plan"])[0],record["expected"])
                self.assertFalse(review(record["plan"],record["actual"])["matched"])
                self.assertEqual(review(record["plan"],record["actual"])["changed_untouched_indices"],[])
            self.assertTrue(any(x["pattern"]=="stack-swap" for x in observed["examples"]))

    def test_cli(self):
        with tempfile.TemporaryDirectory(prefix="缓冲 snapshot ") as td:
            a,b=Path(td)/"计划.json",Path(td)/"实际.json"
            a.write_text(json.dumps(PLAN),encoding="utf-8");pin=hashlib.sha256(a.read_bytes()).hexdigest()
            cmd=[sys.executable,"-S","-B",str(ROOT/"concat_snapshot_receipt.py"),str(a),str(b),"--plan-sha256"]
            b.write_text(json.dumps(expected(PLAN)[0]),encoding="utf-8")
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,0)
            b.write_text(json.dumps(PLAN["original"]),encoding="utf-8")
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,1)
            self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True).returncode,2)
