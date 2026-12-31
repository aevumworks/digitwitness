import hashlib,json,subprocess,sys,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from masked_mean_receipt import review
class MaskedMeanTest(unittest.TestCase):
    def test_denominator_mismatch_not_hidden_by_mean(self):
        g=[{"id":"a","values":[1,99],"excluded":[False,True]},{"id":"b","values":[3,5],"excluded":[False,False]}]
        o=[{"id":"a","mean":"1","count":1},{"id":"b","mean":"4","count":2}]
        self.assertTrue(review(g,o)["match"])
        o[0]["count"]=2;r=review(g,o)
        self.assertEqual(r["wrong_count_ids"],["a"]);self.assertFalse(r["combined_match"])
        self.assertEqual((r["expected_combined"],r["observed_combined"]),("3","5/2"))
        g[1]["values"]=[1,1];o[1]["mean"]="1"
        r=review(g,o);self.assertTrue(r["combined_match"]);self.assertFalse(r["match"])
    def test_exact_fraction_and_cli(self):
        g=[{"id":"a","values":[1,2,2],"excluded":[False,False,False]}]
        o=[{"id":"a","mean":"5/3","count":3}]
        self.assertTrue(review(g,o)["match"])
        with TemporaryDirectory() as d:
            p=Path(d)/"plan";q=Path(d)/"obs";raw=json.dumps(g).encode();p.write_bytes(raw);pin=hashlib.sha256(raw).hexdigest()
            for mean,code in (("5/3",0),("1.666666",1),("1e999999",2)):
                o[0]["mean"]=mean;data=json.dumps(o).encode();q.write_bytes(data)
                c=[sys.executable,"-S","-B","masked_mean_receipt.py",str(p),str(q),"--plan-sha256"]
                self.assertEqual(subprocess.run(c+[pin],capture_output=True).returncode,code)
                self.assertEqual(subprocess.run(c+["0"*64],capture_output=True).returncode,2)
                self.assertEqual(p.read_bytes(),raw);self.assertEqual(q.read_bytes(),data)
    def test_invalid_and_empty(self):
        g=[{"id":"a","values":[1],"excluded":[True]}]
        o=[{"id":"a","mean":"1","count":1}]
        with self.assertRaises(ValueError):review(g,o)
        g[0]["excluded"]=[False];o[0]["id"]="b"
        with self.assertRaises(ValueError):review(g,o)
