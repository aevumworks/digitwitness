import unittest
from classifier_threshold_receipt import review,expected_counts


class ThresholdTests(unittest.TestCase):
    def test_integer_identity(self):
        plan={"scores":[2**53,2**53+1],"labels":[0,1]}
        self.assertTrue(review(plan,[{"threshold":str(2**53+1),"fp":0,"tp":1}])["matched"])
        self.assertFalse(review(plan,[{"threshold":str(2**53),"fp":0,"tp":1}])["matched"])
        self.assertTrue(review(plan,[{"threshold":"+inf","fp":0,"tp":0},{"threshold":"-inf","fp":1,"tp":1}])["matched"])

    def test_negative_and_ties(self):
        self.assertEqual(expected_counts([-9,-9,-8],[0,1,1],"-9"),{"fp":1,"tp":2})
        with self.assertRaises(ValueError):expected_counts([0,1],[0,1],1.0)
        with self.assertRaises(ValueError):expected_counts([0,1],[0,True],"1")


    def test_cli_pin_and_discrepancy(self):
        import hashlib,json,pathlib,subprocess,sys,tempfile
        with tempfile.TemporaryDirectory() as tmp:
            a=pathlib.Path(tmp)/"plan.json";b=pathlib.Path(tmp)/"out.json"
            a.write_text(json.dumps({"scores":[2**53,2**53+1],"labels":[0,1]}),encoding="utf-8")
            pin=hashlib.sha256(a.read_bytes()).hexdigest()
            for cut,digest,code in [(2**53+1,pin,0),(2**53,pin,1),(2**53+1,"0"*64,2)]:
                b.write_text(json.dumps({"rows":[{"threshold":str(cut),"fp":0,"tp":1}]}),encoding="utf-8")
                proc=subprocess.run([sys.executable,"-S","-B","classifier_threshold_receipt.py",str(a),digest,str(b)],
                                    capture_output=True,text=True)
                self.assertEqual(proc.returncode,code,proc.stderr)


if __name__=="__main__":unittest.main()
