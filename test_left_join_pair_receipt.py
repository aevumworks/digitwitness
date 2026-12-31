import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import unittest
from left_join_pair_receipt import review,expected

class LeftJoinPairTests(unittest.TestCase):
    def setUp(self):
        self.left=[{"id":"l1","key":["a",None]},{"id":"l2","key":["b",1]}]
        self.right=[{"id":"r1","key":["a",None]},{"id":"r2","key":["a",None]}]
    def test_null_and_duplicate_key_identity(self):
        self.assertEqual(expected(self.left,self.right,True),[("l1","r1"),("l1","r2"),("l2",None)])
        self.assertEqual(expected(self.left,self.right,False),[("l1",None),("l2",None)])
        self.assertEqual(expected(self.left,self.right,True,inner=True),[("l1","r1"),("l1","r2")])
        corrupt=[["l1","r1"],["l1","r1"],["l2",None]]
        r=review(self.left,self.right,True,corrupt)
        self.assertEqual((r["expected_pairs"],r["observed_pairs"],r["missing_occurrences"],r["extra_occurrences"]),(3,3,1,1))
        self.assertFalse(r["accepted"])
    def test_cli_approved_plan(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"源 数据.json";o=Path(root)/"结果.json"
            raw=json.dumps({"left":self.left,"right":self.right,"match_nulls":True,"inner":False}).encode()
            p.write_bytes(raw); pin=hashlib.sha256(raw).hexdigest()
            script=Path(__file__).parent/"left_join_pair_receipt.py"
            o.write_text(json.dumps([["l2",None],["l1","r2"],["l1","r1"]]))
            command=[sys.executable,"-S","-B",str(script),str(p),str(o),"--plan-sha256",pin]
            self.assertEqual(subprocess.run(command,capture_output=True).returncode,0)
            o.write_text(json.dumps([["l2",None],["l1","r1"],["l1","r1"]]))
            self.assertEqual(subprocess.run(command,capture_output=True).returncode,1)
            command[-1]="0"*64
            self.assertEqual(subprocess.run(command,capture_output=True).returncode,2)
            self.assertEqual(p.read_bytes(),raw)
    def test_invalid_inputs(self):
        for wrong in ([{"id":"x","key":["a",None]},{"id":"x","key":["a",1]}],[{"id":"x","key":[True,1]}],[{"id":"x","key":[1]}]):
            with self.assertRaises(ValueError):expected(wrong,self.right,True)
        with self.assertRaises(ValueError):review(self.left,self.right,True,[["l1",42]])
    def test_native_captures(self):
        for tag,version in (("223","2.2.3"),("312","3.1.2")):
            raw=(Path(__file__).parent/f"null-left-join-{tag}-observed.json").read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),{"223":"e1533c5a436f2bac455c01e8e4be1ff62129ed05ac8f4e7fd6ce246906cae7bf","312":"77f485b3ed9bb60fa552669fae66480ac58f425cff87e4305ac822733fb7ebed"}[tag])
            data=json.loads(raw)
            self.assertEqual(data["pandas"],version)
            self.assertEqual(data["routes"]["left-merge"]["exact"],128)
            self.assertEqual(data["routes"]["left-join"]["wrong"],56)
            self.assertEqual(data["routes"]["left-join"]["errors"],64)
            self.assertEqual(data["routes"]["left-join"]["same_count_wrong"],32)
            self.assertEqual(data["routes"]["inner-join"]["exact"],0 if tag=="223" else 128)
            for row in data["examples"]:
                self.assertEqual(review(row["left"],row["right"],True,row["observed"],inner=row["route"]=="inner-join"),row["receipt"])
