import unittest
from padding_output_receipt import review

def fixture():
    p={"atol":"0.01","features":1,"rows":[{"id":"a","tokens":[0,0,2],"mask":[0,1,1]},
       {"id":"b","tokens":[4,5,0],"mask":[1,1,0]}]}
    actual={"standalone":[{"id":"a","tokens":[0,2],"vectors":[[1],[2]]},
        {"id":"b","tokens":[4,5],"vectors":[[4],[5]]}],
      "batch":[{"id":"a","tokens":[0,0,2],"requested_mask":[0,1,1],"vectors":[[99],[1],[2]]},
        {"id":"b","tokens":[4,5,0],"requested_mask":[1,1,0],"vectors":[[4],[5],[99]]}]}
    return p,actual


class PaddingTest(unittest.TestCase):
    def test_active_mapping_not_pad_id(self):
        p,a=fixture();self.assertTrue(review(p,a)["matched"])
        a["batch"][0]["vectors"][1][0]="1.011"
        r=review(p,a);self.assertFalse(r["matched"])
        self.assertEqual(r["rows"][0]["first_changed"],{"active_ordinal":0,"batch_position":1,"feature":0})
    def test_input_and_roster(self):
        p,a=fixture();a["batch"].reverse();self.assertTrue(review(p,a)["matched"])
        a["batch"][1]["requested_mask"]=[1,0,1]
        self.assertEqual(review(p,a)["rows"][0]["status"],"input_different")
        with self.assertRaises(ValueError):review(p,{"standalone":a["standalone"]*2,"batch":a["batch"]})

    def test_actual_fixture(self):
        from try_padding_output import trial
        self.assertTrue(trial()["demo_ok"])
        p,a=fixture();self.assertFalse(review(p,{"standalone":[],"batch":a["batch"]})["matched"])
    def test_cli(self):
        import hashlib,json,subprocess,sys,tempfile
        from pathlib import Path
        p,a=fixture()
        with tempfile.TemporaryDirectory() as d:
            x=Path(d)/"p.json";y=Path(d)/"a.json"
            x.write_text(json.dumps(p));y.write_text(json.dumps(a))
            before=x.read_bytes(),y.read_bytes()
            cmd=[sys.executable,"-S","-B","padding_output_receipt.py",str(x),str(y),"--plan-sha256"]
            for pin,code in [(hashlib.sha256(before[0]).hexdigest(),0),("0"*64,2)]:
                r=subprocess.run(cmd+[pin],capture_output=True,timeout=10)
                self.assertEqual(r.returncode,code,r.stderr)
            self.assertEqual(before,(x.read_bytes(),y.read_bytes()))
