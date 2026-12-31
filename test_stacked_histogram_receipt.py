import unittest,json,hashlib,subprocess,sys,tempfile
from pathlib import Path
from stacked_histogram_receipt import review

def plan():
    return {"bins":[{"id":"a","baseline":"2.5"},{"id":"b","baseline":"-1"}],"layers":[{"id":"g1","counts":[{"bin":"b","count":"0"},{"bin":"a","count":"2"}]},{"id":"g2","counts":[{"bin":"a","count":"1.5"},{"bin":"b","count":"3"}]}],"absolute_tolerance":"0"}
def rows():
    return [{"layer":g,"bin":b,"origin":o,"extent":e} for g,b,o,e in [("g1","a","2.5","2"),("g1","b","-1","0"),("g2","a","4.5","1.5"),("g2","b","-1","3")]]
class GeometryTests(unittest.TestCase):
    def test_reordered_bins_and_layers(self):
        self.assertTrue(review(plan(),list(reversed(rows())))["matched"])
    def test_starts_and_extents(self):
        r=rows();r[0]["extent"]="-0.5";r[2]["origin"]="2"
        q=review(plan(),r)
        self.assertEqual(q["changed_patches"],[["g1","a"],["g2","a"]])
        self.assertEqual(q["negative_extent_patches"],[["g1","a"]])
    def test_missing_extra_duplicate(self):
        r=rows();r.pop(0);r.append(r[0]);r.append({"layer":"x","bin":"a","origin":"0","extent":"0"})
        q=review(plan(),r);self.assertEqual((q["missing_patches"],q["extra_patches"],q["duplicate_occurrences"]),([["g1","a"]],[["x","a"]],1))
    def test_invalid_approval(self):
        p=plan();p["layers"][0]["counts"][0]["count"]="-1"
        with self.assertRaises(ValueError):review(p,rows())
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=(Path(d)/x for x in ("approved.json","received.json"))
            raw=json.dumps(plan()).encode();a.write_bytes(raw);b.write_text(json.dumps(rows()))
            cmd=[sys.executable,"-S","-B",str(Path(__file__).with_name("stacked_histogram_receipt.py")),str(a),str(b),"--plan-sha256"]
            pin=hashlib.sha256(raw).hexdigest()
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,0)
            b.write_text("[]");self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,1)
            self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True).returncode,2)
            self.assertEqual(a.read_bytes(),raw)
if __name__=="__main__":unittest.main()
