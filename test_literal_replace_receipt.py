import itertools
import json
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest
from literal_replace_receipt import expected, review

def plan(texts=("aAa", "x", None, ""), **kw):
    return dict(pattern="a", replacement=r"\n", n=0, case_mode="ascii-insensitive",
                rows=[{"id":str(i),"text":v} for i,v in enumerate(texts)]) | kw

def rows(wanted):return [{"id":k,"text":v} for k,v in wanted.items()]

class LiteralTests(unittest.TestCase):
    def test_zero_is_identity_and_null_distinct(self):
        p=plan();self.assertEqual(expected(p),{"0":"aAa","1":"x","2":None,"3":""})
        self.assertTrue(review(p,list(reversed(rows(expected(p)))))["matched"])
        actual=rows(expected(p));actual[2]["text"]=""
        self.assertEqual(review(p,actual)["changed_ids"],["2"])
    def test_ascii_literal(self):
        p=plan(("a.AＡa","aAa",None),n=2)
        self.assertEqual(expected(p),{"0":r"\n."+r"\n"+"Ａa","1":r"\n\n"+"a","2":None})
        self.assertEqual(expected(plan(("a..a",),pattern=".",replacement=r"\1",n=-1)),{"0":r"a\1\1a"})
    def test_sensitive_matches_python(self):
        for seq in itertools.product("aA.",repeat=4):
            source="".join(seq)
            for pattern,n,replacement in itertools.product(("a",".","a."),(-1,0,1,2),("X",r"\n",r"\1")):
                self.assertEqual(expected(plan((source,),pattern=pattern,n=n,replacement=replacement,case_mode="sensitive"))["0"],source.replace(pattern,replacement,n))
    def test_identity_and_roster_fail(self):
        p=plan()
        actual=rows(expected(p));actual[0]["text"]="bad";actual.pop(1);actual.extend([actual[0],{"id":"other","text":""}])
        r=review(p,actual);self.assertEqual((r["changed_ids"],r["missing_ids"],r["extra_ids"],r["duplicate_occurrences"]),(["0"],["1"],["other"],1))
    def test_invalid_contract(self):
        for p in (plan(pattern=""),plan(pattern="é"),plan(n=True),plan(n=-2),plan(case_mode="unicode"),plan(rows=[{"id":"x","text":"a"},{"id":"x","text":"b"}]),plan(("a"*100,),n=-1,replacement="x"*1000)):
            with self.assertRaises(ValueError):expected(p)
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=(Path(d)/name for name in ("approved.json","received.json"))
            p=plan();a.write_text(json.dumps(p));b.write_text(json.dumps(rows(expected(p))))
            raw=a.read_bytes();pin=hashlib.sha256(raw).hexdigest()
            cmd=[sys.executable,"-S","-B",str(Path(__file__).with_name("literal_replace_receipt.py")),str(a),str(b),"--plan-sha256"]
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,0)
            b.write_text("[]");self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,1)
            self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True).returncode,2)
            self.assertEqual(a.read_bytes(),raw)
if __name__=="__main__":unittest.main()
