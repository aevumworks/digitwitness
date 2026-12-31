import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from masked_violin_receipt import expected,review

ROOT=Path(__file__).resolve().parent


class MaskedViolin(unittest.TestCase):
    def test_summary_and_absent_artist(self):
        plan=[[None,2,4,6,8],[1,2,None,7]]
        want=expected(plan)
        self.assertEqual(want[0]["mean"],5)
        self.assertEqual(want[1]["median"],2)
        self.assertTrue(review(plan,want)["accepted"])
        want[0]["body_min"]=None
        self.assertEqual(review(plan,want)["affected"],[{"series":0,"fields":["body_min"]}])
        want[0]["body_min"]=float("nan")
        with self.assertRaises(ValueError):review(plan,want)
        for invalid in ([[None,None]],[[1,1]],[[True,2]],[[]]):
            with self.assertRaises(ValueError):expected(invalid)

    def test_actual_native_captures(self):
        for tag in ("3108","3112"):
            r=json.loads((ROOT/f"masked-violin-{tag}-observed.json").read_text())
            self.assertEqual(len(r["cases"]),48)
            bad=0
            for case in r["cases"]:
                actual=review(case["source"],case["observed"])
                self.assertEqual(actual,case["receipt"])
                if not actual["accepted"]:bad+=1
                if case["route"]=="compressed":self.assertTrue(actual["accepted"])
            self.assertEqual(bad,18)

    def test_pinned_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"plan.json";o=Path(d)/"obs.json"
            raw=b"[[1,null,3,5]]";p.write_bytes(raw);pin=hashlib.sha256(raw).hexdigest()
            good=expected(json.loads(raw));o.write_text(json.dumps(good))
            cmd=[sys.executable,"-S","-B",str(ROOT/"masked_violin_receipt.py"),str(p),str(o),"--plan-sha256",pin]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            good[0]["mean"]=99;o.write_text(json.dumps(good))
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            cmd[-1]="0"*64
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
