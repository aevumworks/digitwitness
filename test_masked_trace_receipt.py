import unittest,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from masked_trace_receipt import review
P={"dtype":"complex128","matrix":[[[1,2],[3,0]],[[4,0],[5,-1]]],"mask":[[False,False],[False,False]],"offset":0}
class TraceTests(unittest.TestCase):
    def test_numeric_and_type_separate(self):
        self.assertTrue(review(P,{"dtype":"complex128","value":[6,1]})["matched"])
        self.assertFalse(review(P,{"dtype":"float64","value":6})["value_matched"])
        self.assertTrue(review(P,{"dtype":"complex64","value":[6,1]})["value_matched"])
        q={"dtype":"int64","matrix":[[2**53+1,0],[0,2]],"mask":[[False,False],[False,False]],"offset":0}
        self.assertTrue(review(q,{"dtype":"int64","value":2**53+3})["matched"])
        self.assertFalse(review(q,{"dtype":"float64","value":float(2**53+3)})["value_matched"])
    def test_masks_offsets_and_invalid(self):
        self.assertTrue(review(dict(P,mask=[[True,False],[False,True]]),{"dtype":"complex128","value":[0,0]})["matched"])
        self.assertTrue(review(dict(P,offset=1),{"dtype":"complex128","value":[3,0]})["matched"])
        for q in (dict(P,mask=[[1,0],[0,0]]),dict(P,offset=True),dict(P,matrix=[[[1,2]]]),dict(P,dtype="complex64",matrix=[[[2**24+1,0],[0,0]],[[0,0],[0,0]]])):
            with self.assertRaises(ValueError):review(q,{"dtype":"complex128","value":[0,0]})
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"plan";o=Path(d)/"obs";p.write_text(json.dumps(P));o.write_text(json.dumps({"dtype":"complex128","value":[6,1]}))
            pin=hashlib.sha256(p.read_bytes()).hexdigest()
            def run(h):return subprocess.run([sys.executable,"-S","-B","masked_trace_receipt.py",str(p),str(o),"--require-plan-sha256",h],capture_output=True).returncode
            self.assertEqual(run(pin),0);self.assertEqual(run("0"*64),2)
            o.write_text('{"dtype":"float64","value":6}');self.assertEqual(run(pin),1)
            o.write_text('{"dtype":"float64","dtype":"int64","value":6}');self.assertEqual(run(pin),2)
if __name__=="__main__":unittest.main()
