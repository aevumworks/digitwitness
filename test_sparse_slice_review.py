import copy
import json
from pathlib import Path
import unittest
import subprocess
import sys
import tempfile
from sparse_slice_review import review,sha
ROOT=Path(__file__).resolve().parent
PLAN=ROOT/"examples"/"sparse-slice-plan.json"
CAPTURE=ROOT/"examples"/"sparse-slice-captured.json"
PIN="550b77690f661153929d078506ca796114a033462dc986b48be136ec55078d77"

class SparseReviewTest(unittest.TestCase):
    def setUp(self):
        self.raw=PLAN.read_bytes()
        self.c=json.loads(CAPTURE.read_bytes())
    def check(self,c):
        return review(self.raw,PIN,json.dumps(c).encode())
    def test_native(self):
        self.assertEqual(self.check(self.c)["matches"],10)
    def test_semantic_difference(self):
        for modify in (
            lambda r:r["values"].__setitem__(0,r["values"][0]+1),
            lambda r:r.update(kind="block" if r["kind"]=="integer" else "integer"),
            lambda r:r.update(fill=10),
            lambda r:r.update(length=r["length"]+1),
            lambda r:(r["positions"].pop(),r["values"].pop()),
        ):
            c=copy.deepcopy(self.c);row=c["cases"][0]["result"];modify(row)
            self.assertEqual(self.check(c)["matches"],9)
    def test_explicit_fill_loss(self):
        c=copy.deepcopy(self.c);row=c['cases'][0]['result']
        i=row['values'].index(row['fill'])
        row['positions'].pop(i);row['values'].pop(i)
        self.assertEqual(self.check(c)['matches'],9)
    def test_invalid(self):
        for modify in (
            lambda c:c.update(plan_sha256="0"*64),
            lambda c:c["cases"].pop(),
            lambda c:c["cases"].append(c["cases"][0]),
            lambda c:c["cases"][0]["result"]["positions"].__setitem__(0,True),
            lambda c:c["cases"][0]["result"]["values"].__setitem__(0,1.0),
        ):
            c=copy.deepcopy(self.c);modify(c)
            with self.assertRaises(ValueError):self.check(c)
        with self.assertRaises(ValueError):review(self.raw,"0"*64,CAPTURE.read_bytes())
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            q=Path(d)/"capture.json"
            for expected,modify in (
                (0,lambda c:None),
                (1,lambda c:c["cases"][0]["result"]["values"].__setitem__(0,99)),
                (2,lambda c:c.update(plan_sha256="0"*64)),
            ):
                c=copy.deepcopy(self.c);modify(c);q.write_text(json.dumps(c))
                cmd=[sys.executable,"-S","-B",str(ROOT/"sparse_slice_review.py"),str(PLAN),str(q),"--require-plan-sha256",PIN]
                r=subprocess.run(cmd,capture_output=True,text=True)
                self.assertEqual(r.returncode,expected,r.stderr)
