import json,hashlib,random,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from keyed_join_aggregate_receipt import review,expected

class KeyedJoinTest(unittest.TestCase):
    def test_materialized_oracle(self):
        r=random.Random(1455)
        keys=[None,"a","A","中文","", "é","e\u0301"]
        for _ in range(600):
            left=[[r.choice(keys),r.choice([None,-9,0,7,200])] for _ in range(r.randrange(15))]
            right=[r.choice(keys) for _ in range(r.randrange(15))]
            # Separate explicit nested-loop join with SQL NULL semantics.
            expand=[]
            for k,amount in left:
                matches=[j for j in right if k is not None and j is not None and k==j]
                for j in matches or [None]:expand.append((k,amount,j))
            out={}
            for k in set(x[0] for x in expand):
                group=[x[1] for x in expand if x[0]==k];values=[x for x in group if x is not None]
                out[k]=(len(group),len(values),sum(values) if values else None)
            self.assertEqual(expected({"left":left,"right":right}),out)
    def test_equal_total_wrong_binding(self):
        plan={"left":[["A",4],["B",9],[None,None]],"right":["A","B",None,None]}
        correct=[["A",1,1,4],["B",1,1,9],[None,1,0,None]]
        self.assertTrue(review(plan,correct)["matched"])
        swapped=[["A",1,1,9],["B",1,1,4],[None,1,0,None]]
        result=review(plan,swapped)
        self.assertEqual(result["expected_joined_rows"],result["observed_joined_rows"])
        self.assertEqual(len(result["differences"]),2)
        self.assertFalse(result["matched"])
        with self.assertRaises(ValueError):review(plan,correct+correct[:1])
        with self.assertRaises(ValueError):review(plan,[["A",1,0,0]])
    def test_large(self):
        plan={"left":[["A",2**31-1]]*100000,"right":["A"]*100000}
        self.assertEqual(expected(plan)["A"],(10**10,10**10,(2**31-1)*10**10))
    def test_cli_pin(self):
        with TemporaryDirectory() as d:
            a=Path(d)/"plan.json";b=Path(d)/"actual.json"
            a.write_text(json.dumps({"left":[["A",4]],"right":["A","A"]}))
            pin=hashlib.sha256(a.read_bytes()).hexdigest()
            cmd=[sys.executable,"-S","-B",str(Path(__file__).with_name("keyed_join_aggregate_receipt.py")),str(a),str(b),"--require-plan-sha256"]
            for actual,code in [([["A",2,2,8]],0),([["A",2,2,4]],1),([],1),([["A",2,0,0]],2)]:
                b.write_text(json.dumps(actual))
                self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,code)
            self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True).returncode,2)
    def test_fixed_native_actual_tables(self):
        raw=Path(__file__).with_name("keyed-join-aggregate-observed.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"9c85eed716a46203e1fd9cdcd65749193c704856babcb432cf6faf007de53c1e")
        rows=json.loads(raw)
        self.assertEqual(len(rows),41)
        self.assertEqual(sum(row["matched"] for row in rows),40)
        for row in rows:
            self.assertEqual(review(row["plan"],row["actual"])["matched"],row["matched"])
