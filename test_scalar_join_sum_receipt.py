import hashlib,json,random,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from scalar_join_sum_receipt import review,expected
class SumReceiptTest(unittest.TestCase):
    def test_nested_join_oracle(self):
        rng=random.Random(150)
        for i in range(600):
            left=[rng.choice([None,-4,-1,0,1,4]) for _ in range(rng.randrange(15))]
            right=[rng.choice([None,-4,-1,0,1,4]) for _ in range(rng.randrange(15))]
            bound=rng.randint(-5,6);key=rng.randint(-4,4)
            plan=dict(left=left,right=right,filter_gt=bound,right_equals=key)
            # Independent materialized left join and then WHERE, including duplicate right keys.
            expanded=[(x,y) for x in left for y in ([r for r in right if r is not None and r==key] or [None])]
            nums=[x for x,y in expanded if x is not None and x>bound]
            result=expected(plan)
            self.assertEqual(result["expected_sum"],sum(nums) if nums else None)
            self.assertEqual(result["expected_joined_rows"],len(nums))
            self.assertEqual(review(plan,{"status":"ok","sum":sum(nums) if nums else None})["status"],"match")
    def test_large_no_join_materialization(self):
        plan={"left":[2**31-1]*100000,"right":[0]*100000,"filter_gt":0,"right_equals":0}
        r=expected(plan)
        self.assertEqual(r["expected_joined_rows"],10**10)
        self.assertEqual(r["expected_sum"],(2**31-1)*10**10)
    def test_cli_status_and_pinned_null(self):
        with TemporaryDirectory() as tmp:
            a=Path(tmp)/"plan.json";b=Path(tmp)/"actual.json"
            a.write_text(json.dumps(dict(left=[70,71],right=[],filter_gt=0,right_equals=0)))
            pin=hashlib.sha256(a.read_bytes()).hexdigest()
            args=[sys.executable,"-S","-B",str(Path(__file__).with_name("scalar_join_sum_receipt.py")),str(a),str(b),"--require-plan-sha256"]
            for obj,code in [({"status":"ok","sum":141},0),({"status":"ok","sum":None},1),({"status":"error"},1),({"status":"unavailable"},2),({"status":"ok","sum":True},2)]:
                b.write_text(json.dumps(obj))
                self.assertEqual(subprocess.run(args+[pin],capture_output=True).returncode,code)
            self.assertEqual(subprocess.run(args+["0"*64],capture_output=True).returncode,2)
    def test_pinned_native_capture(self):
        from collections import Counter
        root=Path(__file__).resolve().parent
        for tag,pin,errors in [
            ("156","e4f85a13d706752a9837d18d5eaf53d05e3deb6fdcb8db4ad5edf675e9c29c21",0),
            ("201","bb0ccfd7a446e41de8c6e3066a1f4296e7fd73b3186319fb036d5773145d8904",8)]:
            raw=(root/f"duckdb-scalar-join-{tag}-observed.json").read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            rows=json.loads(raw)['cases']
            self.assertEqual(len(rows),128)
            self.assertEqual(Counter(x['status'] for x in rows),Counter({'match':128-errors,'error':errors}))
            self.assertTrue(all(x['got']==x['expected'] for x in rows if x['status']=='match'))
            self.assertTrue(all(x['order'] and x['error']=='ConversionException' for x in rows if x['status']=='error'))
