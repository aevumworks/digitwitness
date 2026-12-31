import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from polar_bar_receipt import prepare,review

ROOT=Path(__file__).resolve().parent
PINS={
 "polar-bar-3108-observed.json":"367f72a55e79507389e2aa1078f260753bb6d03e66387643111d137f018fe530",
 "polar-bar-3112-observed.json":"3c1efeb45c08e87740655a1a190bca3b5595eb2101906c95d6868b1d2c24a7ff",
}

def plan():
    return [dict(id="A",theta=0.5,width=0.4,bottom=0,height=0,color="#aa0011"),
            dict(id="B",theta=1.5,width=0.4,bottom=0,height=None,color="#0011aa"),
            dict(id="C",theta=2.5,width=0.4,bottom=0,height=2,color="#11aa00")]

class PolarBarReceiptTests(unittest.TestCase):
    def test_missing_zero_and_position(self):
        p=plan();o=prepare(p)
        r=review(p,o)
        self.assertTrue(r["matched"])
        self.assertEqual(r["retained_zero_ids"],["A"])
        self.assertEqual(r["excluded_missing_ids"],["B"])
        self.assertIsNone(p[1]["height"])
        self.assertEqual(review(p,[dict(p[1],height=0)]+o)["extra_ids"],["B"])
        o[-1]["theta"]=1.5
        self.assertEqual(review(p,o)["changed"],[{"id":"C","fields":["theta"]}])
    def test_invalid_and_order(self):
        p=plan();o=prepare(p)
        self.assertFalse(review(p,o[::-1])["order_matches"])
        for bad in [dict(p[0],height=float("nan")),dict(p[0],theta=None),
                    dict(p[0],width=0),dict(p[0],color="blue")]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                prepare([bad])
        with self.assertRaises(ValueError):review(p,o+[o[0]])
        with self.assertRaises(ValueError):review(p,[p[1]])
    def test_pinned_native_rasters_and_identity(self):
        for f,pin in PINS.items():
            raw=(ROOT/f).read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            v=json.loads(raw);c=v["counts"]
            self.assertEqual((c["plans"],c["renders"],c["batch_receipt_pass"],c["manual_pixels_match"]),(32,128,32,32))
            self.assertEqual((c["zero_pixels_match"],c["zero_receipt_reject"],c["compacted_receipt_reject"]),(32,30,22))
            for e in v["examples"]:
                self.assertTrue(review(e["plan"],e["observed"])["matched"])
                self.assertTrue(e["zero_pixels_match"])
                self.assertFalse(review(e["plan"],e["zero"])["matched"])
                self.assertFalse(review(e["plan"],e["compacted"])["matched"])
    def test_cli_pin_and_unicode(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/"计划 数据.json";o=Path(temp)/"实际 图形.json"
            raw=json.dumps(plan()).encode();p.write_bytes(raw)
            cmd=[sys.executable,"-S","-B",str(ROOT/"polar_bar_receipt.py"),str(p),str(o),"--plan-sha256",hashlib.sha256(raw).hexdigest()]
            o.write_text(json.dumps(prepare(plan())),encoding="utf8")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            o.write_text("[]",encoding="utf8")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            p.write_bytes(raw+b" ")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
