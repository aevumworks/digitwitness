import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import unittest
from visual_chart_review import compare
from pie_label_receipt import expected
from masked_stack_area_receipt import expected as area_expected

class VisualChartTests(unittest.TestCase):
    def setUp(self):
        self.plan={"charts":[{"id":"n","kind":"stream-norm","approved":{"values":[1,9],"mode":"linear","vmin":None,"vmax":None}},
                             {"id":"a","kind":"stack-area","approved":{"layers":[[1,None,3],[2,1,0]]}},
                             {"id":"p","kind":"pie-label","approved":{"weights":[1,1,1,1],"center":[3,3],"radius":1,"distance":1.15,"start":0,"ccw":True,"rotate":True}}]}
        self.good=[{"id":"n","kind":"stream-norm","observed":[1,9]},
                   {"id":"a","kind":"stack-area","observed":area_expected(self.plan["charts"][1]["approved"]["layers"])},
                   {"id":"p","kind":"pie-label","observed":expected(**self.plan["charts"][2]["approved"])}]
    def test_approved_roster_and_kind(self):
        self.assertTrue(compare(self.plan,self.good[::-1])["accepted"])
        self.assertEqual(compare(self.plan,[])["missing_ids"],["a","n","p"])
        self.assertEqual(compare(self.plan,self.good[:-1])["missing_ids"],["p"])
        extra=dict(self.good[0],id="extra")
        self.assertEqual(compare(self.plan,self.good+[extra])["extra_ids"],["extra"])
        with self.assertRaises(ValueError):compare(self.plan,self.good+self.good[:1])
        wrong=[dict(x) for x in self.good];wrong[0]["kind"]="pie-label"
        with self.assertRaises(ValueError):compare(self.plan,wrong)
    def test_per_chart_discrepancy(self):
        wrong=[dict(x) for x in self.good];wrong[0]["observed"]=[4,4]
        r=compare(self.plan,wrong)
        self.assertFalse(r["accepted"])
        self.assertEqual([x["id"] for x in r["rows"] if not x["receipt"]["accepted"]],["n"])
    def test_actual_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/"图表 计划.json";b=Path(tmp)/"结果.json"
            raw=json.dumps(self.plan).encode();a.write_bytes(raw);out=json.dumps(self.good).encode();b.write_bytes(out)
            cmd=[sys.executable,"-S","-B",str(Path(__file__).parent/"visual_chart_review.py"),str(a),str(b),"--plan-sha256",hashlib.sha256(raw).hexdigest()]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            self.assertEqual(a.read_bytes(),raw);self.assertEqual(b.read_bytes(),out)
            b.write_text("[]");self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            cmd[-1]="0"*64;self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
    def test_native_captures(self):
        for tag,version in (("3110","3.11.0"),("3112","3.11.2")):
            raw=(Path(__file__).parent/f"visual-chart-{tag}-observed.json").read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),{"3110":"9dd011761137b40b78a5d1e5f04b42cb266e0428d6c520bb7745b1d3398298d0","3112":"113e5e93c11be31502de60b6feaee794e095b17d0a627b8de688b12c008dec79"}[tag])
            data=json.loads(raw)
            self.assertEqual(data["matplotlib"],version)
            self.assertEqual([r["exit"] for r in data["rows"]],[0,1,0,1,2,2])
            self.assertEqual(data["rows"][1]["bad_ids"],["area","flow","pie"])
            self.assertTrue(all(r["inputs_unchanged"] for r in data["rows"]))
