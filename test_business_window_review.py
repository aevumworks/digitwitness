import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parent
FILE=ROOT/"examples"/"pandas-business-window-captured.json"
PIN="603301e82b80b0fc98bd759c770f99ef3875c55c8014e48201d351d9b0d1fb4a"
def encode(x):return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def sha(x):return hashlib.sha256(x).hexdigest()
class WindowReviewTest(unittest.TestCase):
    def test_cli(self):
        raw=FILE.read_bytes();self.assertEqual(sha(raw),PIN)
        cases=json.loads(raw)
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/"plan.json";b=Path(tmp)/"candidate.json"
            def run(plan,candidate,rc,pin=None):
                approved=encode(plan);a.write_bytes(approved)
                b.write_bytes(candidate if isinstance(candidate,bytes) else encode(candidate))
                r=subprocess.run([sys.executable,"-S","-B",str(ROOT/"business_window_review.py"),str(a),str(b),
                    "--require-plan-sha256",pin or sha(approved)],capture_output=True,text=True)
                self.assertEqual(r.returncode,rc,(r.stdout,r.stderr))
                return json.loads(r.stdout)
            for label,row in cases.items():
                with self.subTest(label=label):
                    run(row["plan"],row["native"],int(label in {"descending-both","descending-left"}))
                    run(row["plan"],row["corrected"],0)
            x=cases["descending-both"];p=x["plan"];original=x["corrected"]
            ids=[r["id"] for r in p["rows"]]
            z=copy.deepcopy(original);z["windows"][ids[1]]=[ids[0],ids[-1]]
            self.assertEqual(run(p,z,1)["mismatching_ids"],[ids[1]])
            z=copy.deepcopy(original);z["windows"][ids[1]].reverse();run(p,z,1)
            z=copy.deepcopy(original);z["windows"].pop(ids[0]);run(p,z,2)
            z=copy.deepcopy(original);z["windows"][ids[0]]=[ids[0],ids[0]];run(p,z,2)
            z=copy.deepcopy(original);z["plan_sha256"]="0"*64;run(p,z,2)
            run(p,original,2,pin="0"*64)
            run(p,b'{"schema":"a","schema":"b"}',2)
