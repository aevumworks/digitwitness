import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from chunk_search_receipt import expected,review
ROOT=Path(__file__).resolve().parent
P={"chunks":[[2,4,None],[None,None]],"needles":[1,2,4,8,None],"side":"left","null_placement":"end"}
class ChunkSearchTests(unittest.TestCase):
    def test_end_and_ties(self):
        self.assertEqual(expected(P)[0],[0,0,1,2,None])
        r=review(P,[0,0,1,3,None])
        self.assertEqual(r["outside_non_null_window_indices"],[3])
        self.assertFalse(r["matched"])
        self.assertEqual(expected({**P,"side":"right"})[0],[0,1,2,2,None])
        p={**P,"chunks":[[2,2],[4,None],[]]}
        self.assertEqual(expected(p)[0],[0,0,2,3,None])

    def test_start_and_exact_large(self):
        p={**P,"chunks":[[None],[None,2],[4]],"null_placement":"start"}
        self.assertEqual(expected(p)[0],[2,2,3,4,None])
        q={**P,"chunks":[[2**63-2,2**63-1,None]],"needles":[2**63-2,2**63-1]}
        self.assertEqual(expected(q)[0],[0,1])

    def test_malformed_and_roster(self):
        for chunks in ([[2,None,4]],[[4,2,None]],[[None,None]],[[False,2]]):
            with self.assertRaises(ValueError):expected({**P,"chunks":chunks})
        self.assertEqual(review(P,[0,0,1,2])["missing_positions"],1)
        self.assertEqual(review(P,[0,0,1,2,2])["null_mismatch_indices"],[4])

    def test_native_pins(self):
        raw=(ROOT/"chunk-search-2700-observed.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"fcd8cbfb9ecfb86ff8bdd83678f83aa7f96f26a01eb83c463b5b4fbb585a0166")
        r=json.loads(raw);counts=r["counts"]
        self.assertEqual(sum(x["calls"] for x in counts.values()),4692)
        self.assertEqual(sum(x["needles"] for x in counts.values()),31084)
        self.assertEqual(sum(x["wrong_calls"] for x in counts.values()),624)
        self.assertEqual(sum(x["wrong_needles"] for x in counts.values()),936)
        self.assertEqual(sum(x["null_wrong"] for x in counts.values()),0)
        for e in r["examples"]:
            p={k:e[k] for k in ("chunks","needles","side","null_placement")}
            self.assertEqual(expected(p)[0],e["expected"])
            self.assertFalse(review(p,e["actual"])["matched"])

    def test_cli(self):
        with tempfile.TemporaryDirectory(prefix="分块 search ") as td:
            a,b=Path(td)/"计划.json",Path(td)/"结果.json"
            a.write_text(json.dumps(P),encoding="utf-8");pin=hashlib.sha256(a.read_bytes()).hexdigest()
            cmd=[sys.executable,"-S","-B",str(ROOT/"chunk_search_receipt.py"),str(a),str(b),"--plan-sha256"]
            b.write_text(json.dumps(expected(P)[0]),encoding="utf-8")
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,0)
            b.write_text(json.dumps([0,0,1,3,None]),encoding="utf-8")
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,1)
            self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True).returncode,2)
