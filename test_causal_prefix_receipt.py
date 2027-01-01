import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from causal_prefix_receipt import review


def data():
    p={"atol":"0.001","features":2,"cases":[{"id":"one","base_tokens":[1,2,3],"variant_tokens":[1,2,9]}]}
    a={"cases":[{"id":"one","base":{"tokens":[1,2,3],"vectors":[[0,1],[1,2],[2,3]]},
                   "variant":{"tokens":[1,2,9],"vectors":[[0,1],[1,2],[2,9]]}}]}
    return p,a


class CausalTest(unittest.TestCase):
    def test_controls(self):
        p,a=data()
        self.assertEqual(review(p,a)[1],0)
        a["cases"][0]["variant"]["vectors"][1][0]="1.001"
        self.assertEqual(review(p,a)[1],0)
        a["cases"][0]["variant"]["vectors"][1][0]="1.0011"
        r,code=review(p,a);self.assertEqual(code,1);self.assertEqual(r["cases"][0]["first_changed"],[1,0])
        a["cases"][0]["variant"]["vectors"]=[[0,1],[1,2],[2,3]]
        self.assertEqual(review(p,a)[1],2)
    def test_observation_roster(self):
        p,a=data()
        self.assertEqual(review(p,{"cases":[]})[1],1)
        with self.assertRaises(ValueError):review(p,{"cases":a["cases"]*2})
        a["cases"][0]["variant"]["tokens"]=[1,2,8]
        with self.assertRaises(ValueError):review(p,a)
    def test_cli(self):
        p,a=data()
        with tempfile.TemporaryDirectory() as d:
            x=Path(d)/"plan.json";y=Path(d)/"actual.json"
            x.write_text(json.dumps(p));y.write_text(json.dumps(a))
            before=x.read_bytes(),y.read_bytes()
            cmd=[sys.executable,"-S","-B","causal_prefix_receipt.py",str(x),str(y),"--plan-sha256"]
            for pin,code in [(hashlib.sha256(before[0]).hexdigest(),0),("0"*64,2)]:
                r=subprocess.run(cmd+[pin],capture_output=True,timeout=10)
                self.assertEqual(r.returncode,code,r.stderr)
            self.assertEqual(before,(x.read_bytes(),y.read_bytes()))

    def test_actual_capture(self):
        from try_causal_prefix import trial
        self.assertTrue(trial()["demo_ok"])
