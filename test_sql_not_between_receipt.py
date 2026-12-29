import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from sql_not_between_receipt import truth,review

class NotBetweenTests(unittest.TestCase):
    def test_truth_table_and_partition(self):
        for value,lower,upper,wanted in [(0,1,None,True),(0,-1,None,None),(0,None,-1,True),
            (0,None,1,None),(0,0,0,False),(1,0,0,True),(None,0,1,None),
            (0,None,None,None),(0,1,-1,True)]:
            self.assertIs(truth(value,lower,upper),wanted)
        rows=[{"id":"a","value":0,"lower":1,"upper":None},
              {"id":"b","value":0,"lower":0,"upper":0},
              {"id":"c","value":None,"lower":0,"upper":1}]
        correct={"true":["a"],"false":["b"],"unknown":["c"]}
        wrong={"true":["b"],"false":["a"],"unknown":["c"]}
        self.assertTrue(review(rows,correct)["matched"])
        self.assertFalse(review(rows,wrong)["matched"])
        with self.assertRaises(ValueError):review(rows,{"true":["a"],"false":["a"],"unknown":["c"]})
        with self.assertRaises(ValueError):truth(True,0,1)
        with self.assertRaises(ValueError):truth(1.0,0,1)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);plan=root/"approved.json";capture=root/"capture.json"
            raw=json.dumps(rows).encode();plan.write_bytes(raw);pin=hashlib.sha256(raw).hexdigest()
            for data,exit_code in ((correct,0),(wrong,1)):
                observed=json.dumps(data).encode();capture.write_bytes(observed)
                result=subprocess.run([sys.executable,"-S","-B","-m","sql_not_between_receipt",str(plan),
                    str(capture),"--require-approved-sha256",pin],capture_output=True)
                self.assertEqual(result.returncode,exit_code,result.stderr)
                self.assertEqual(json.loads(result.stdout)["matched"],exit_code==0)
                self.assertEqual(plan.read_bytes(),raw);self.assertEqual(capture.read_bytes(),observed)
