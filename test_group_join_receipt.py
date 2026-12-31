import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from group_join_receipt import review,expected

class GroupJoinTests(unittest.TestCase):
    def test_literal_nulls_zero_duplicates_and_row_identity(self):
        p={"width":2,"include_null_groups":True,"match_nulls":True,
           "source":[{"id":"s1","key":[None,1],"value":99},{"id":"s2","key":["x",1],"value":3},{"id":"s3","key":["x",1],"value":-3}],
           "left":[{"id":"a","key":[None,1]},{"id":"b","key":["x",1]},{"id":"c","key":["y",1]}]}
        self.assertEqual(expected(p),{"a":99,"b":0,"c":None})
        self.assertEqual(expected(dict(p,match_nulls=False)),{"a":None,"b":0,"c":None})
        self.assertEqual(expected(dict(p,include_null_groups=False)),{"a":None,"b":0,"c":None})
        exact=[{"id":i,"value":v} for i,v in expected(p).items()]
        self.assertTrue(review(p,list(reversed(exact)))["matched"])
        wrong=[{"id":"a","value":None},{"id":"b","value":0},{"id":"c","value":99}]
        self.assertEqual(review(p,wrong)["changed_ids"],["a","c"])
        self.assertFalse(review(p,exact+[exact[0]])["matched"])
        self.assertEqual(review(p,exact[:-1])["missing_ids"],["c"])
        with tempfile.TemporaryDirectory(prefix="表格 join ") as d:
            a,b=Path(d)/"plan.json",Path(d)/"observed.json";raw=json.dumps(p).encode();a.write_bytes(raw)
            cmd=[sys.executable,"-S","-B","group_join_receipt.py",str(a),str(b),"--plan-sha256",hashlib.sha256(raw).hexdigest()]
            for obs,code in ((exact,0),(wrong,1)):
                b.write_text(json.dumps(obs));r=subprocess.run(cmd,capture_output=True);self.assertEqual(r.returncode,code,r.stderr)
                self.assertEqual(json.loads(r.stdout),review(p,obs))
            self.assertEqual(subprocess.run(cmd[:-1]+["0"*64],capture_output=True).returncode,2)
            self.assertEqual(a.read_bytes(),raw)
if __name__=="__main__":unittest.main()
