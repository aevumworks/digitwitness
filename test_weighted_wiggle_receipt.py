from fractions import Fraction
from pathlib import Path
import hashlib,json,subprocess,sys,tempfile,unittest
from weighted_wiggle_receipt import expected,review
ROOT=Path(__file__).resolve().parent

def plan(rows):
    return {"columns":[str(j) for j in range(len(rows[0]))],
            "layers":[{"id":str(i),"values":row} for i,row in enumerate(rows)],
            "absolute_tolerance":"0.000000001"}

def capture(p,shift=0):
    want,_=expected(p)
    return [{"layer":i,"column":j,"lower_hex":float(a+shift).hex(),"upper_hex":float(b+shift).hex()}
            for (i,j),(a,b) in want.items()]

class WeightedWiggleTests(unittest.TestCase):
    def test_hand_calculated(self):
        p=plan([[2,4],[2,2]])
        want,_=expected(p)
        self.assertEqual(want["0","0"],(Fraction(-2),Fraction(0)))
        self.assertEqual(want["0","1"],(Fraction(-8,3),Fraction(4,3)))
        self.assertEqual(want["1","1"],(Fraction(4,3),Fraction(10,3)))
        self.assertTrue(review(p,capture(p))["matched"])
        wrong=review(p,capture(p,1))
        self.assertEqual(len(wrong["changed_bands"]),4)
        self.assertEqual(wrong["wrong_thickness_bands"],[])

    def test_zero_mass(self):
        p=plan([[1,0,1],[0,0,0]])
        want,_=expected(p)
        self.assertEqual(want["0","1"],(Fraction(1,2),Fraction(1,2)))
        self.assertTrue(review(p,capture(p))["matched"])
        self.assertTrue(review(plan([[0,0],[0,0]]),capture(plan([[0,0],[0,0]])))["matched"])

    def test_roster(self):
        p=plan([[2,4],[2,2]]);r=capture(p)
        self.assertEqual(review(p,r[:-1])["missing_bands"],[["1","1"]])
        self.assertEqual(review(p,r+r[:1])["duplicate_occurrences"],1)
        r[0]["upper_hex"]=float(-3).hex()
        report=review(p,r)
        self.assertEqual(report["inverted_bands"],[["0","0"]])
        self.assertEqual(report["wrong_thickness_bands"],[["0","0"]])
        with self.assertRaises(ValueError):expected(plan([[1,-1]]))

    def test_capture_pins(self):
        for suf,digest in (("3108","e98ed7024d01a4bd05b6b21c463eaecba7c20510653d565e1e8584dcddf8878a"),
                           ("3112","ce9a9e24740385ca193342be0072cb55a2d767d5c3d334ea37a1d0c7850115c5")):
            raw=(ROOT/f"weighted-wiggle-{suf}-observed.json").read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),digest)
            data=json.loads(raw);counts=data["counts"]
            self.assertEqual(sum(x["charts"] for x in counts.values()),145)
            self.assertEqual(sum(x["wrong_charts"] for x in counts.values()),78)
            self.assertEqual(sum(x["thickness_wrong"] for x in counts.values()),0)
            for e in data["examples"]:
                p=plan(e["rows"]);want,_=expected(p)
                self.assertEqual([[[str(x) for x in want[str(i),str(j)]] for j in range(len(row))] for i,row in enumerate(e["rows"])],e["expected"])
                observed=[{"layer":str(i),"column":str(j),"lower_hex":a,"upper_hex":b} for i,row in enumerate(e["actual"]) for j,(a,b) in enumerate(row)]
                report=review(p,observed)
                self.assertFalse(report["matched"])
                self.assertEqual(report["wrong_thickness_bands"],[])

    def test_cli(self):
        p=plan([[2,4],[2,2]])
        with tempfile.TemporaryDirectory(prefix="图层 wiggle ") as td:
            a,b=Path(td)/"计划.json",Path(td)/"结果.json"
            a.write_text(json.dumps(p),encoding="utf-8");pin=hashlib.sha256(a.read_bytes()).hexdigest()
            cmd=[sys.executable,"-S","-B",str(ROOT/"weighted_wiggle_receipt.py"),str(a),str(b),"--plan-sha256"]
            b.write_text(json.dumps(capture(p)),encoding="utf-8")
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,0)
            b.write_text(json.dumps(capture(p,1)),encoding="utf-8")
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,1)
            self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True).returncode,2)
