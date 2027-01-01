from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from equal_width_binary64 import assign,parse_plan


class ExactBinsTests(unittest.TestCase):
    def test_endpoint_policy(self):
        self.assertEqual(assign([0.0,0.25,0.5,0.75,1.0],4),[0,1,2,3,3])
        mx=float.fromhex("0x1.fffffffffffffp+1023")
        self.assertEqual(assign([-mx,0.0,mx],2),[0,1,1])
        tiny=math.ulp(0.0)
        self.assertEqual(assign([-tiny,0.0,tiny],4),[0,2,3])
        self.assertEqual(assign([1.0,math.nextafter(1.0,2.0)],4096),[0,4095])

    def test_independent_fraction_oracle(self):
        rng=random.Random(13)
        total=0
        for _ in range(300):
            values=[math.ldexp(rng.uniform(-1,1),rng.randint(-1073,1023)) for _ in range(13)]
            lo,hi=map(Fraction.from_float,(min(values),max(values)))
            for n in (1,2,3,4,16,4096):
                want=[]
                for x in values:
                    q=(Fraction.from_float(x)-lo)*n/(hi-lo)
                    want.append(min(n-1,q.numerator//q.denominator))
                self.assertEqual(assign(values,n),want)
                total+=len(values)
        self.assertEqual(total,23400)

    def test_refuse_degenerate_or_invalid(self):
        for data in ([0.0,-0.0],[1.0,1.0],[0.0,float("inf")],[float("nan"),1.0],[0,1]):
            with self.assertRaises(ValueError):
                assign(data,3)
        for n in (False,0,4097):
            with self.assertRaises(ValueError):
                assign([0.,1.],n)
        with self.assertRaises(ValueError):
            parse_plan({"values":["0.0","1.0"],"bins":2})

    def test_archived_native_capture(self):
        path=Path(__file__).with_name("equal-width-binary64-observed.json")
        report=json.loads(path.read_text())
        self.assertEqual((report["pandas"],report["numpy"]),("2.2.3","2.3.5"))
        later=json.loads(Path(__file__).with_name("equal-width-binary64-pandas3-observed.json").read_text())
        self.assertEqual((later["pandas"],later["numpy"]),("3.0.0","2.3.5"))
        self.assertEqual(later["rows"],report["rows"])
        rows=report["rows"]
        self.assertEqual(len(rows),36)
        self.assertEqual(sum(r["exact"] is not None for r in rows),32)
        self.assertEqual(sum(r["pandas"]["status"]=="error" for r in rows),25)
        self.assertEqual(sum(r["pandas"]["status"]=="returned" and r["pandas"]["assigned"]!=len(r["values"]) for r in rows),3)
        self.assertEqual(sum(r["numpy"]["status"]=="error" for r in rows),27)
        self.assertEqual(sum(r["numpy"]["counts_match_exact"] is True for r in rows),9)
        for r in rows:
            vals=[float.fromhex(x) for x in r["values"]]
            if r["exact"] is not None:
                self.assertEqual(assign(vals,r["bins"]),r["exact"])
                self.assertEqual(sum(r["exact_counts"]),len(vals))

    def test_pinned_cli_labels_not_only_counts(self):
        script=Path(__file__).with_name("equal_width_binary64.py")
        with TemporaryDirectory() as tmp:
            plan=Path(tmp)/"approved.json";observed=Path(tmp)/"observed.json"
            raw=json.dumps({"values":[x.hex() for x in (-1e308,0.0,1e308)],"bins":2}).encode()
            plan.write_bytes(raw);pin=hashlib.sha256(raw).hexdigest()
            def run(*args,digest=pin):
                return subprocess.run([sys.executable,"-I","-S",str(script),str(plan),
                                       "--require-plan-sha256",digest,*args],capture_output=True)
            produced=run()
            self.assertEqual(produced.returncode,0)
            self.assertEqual(json.loads(produced.stdout)["labels"],[0,1,1])
            for labels,expected in [([0,1,1],0),([1,0,1],1),([0,1],1),([0,1,1,1],1),([True,1,1],2)]:
                observed.write_text(json.dumps(labels))
                result=run("--observed",str(observed))
                self.assertEqual(result.returncode,expected)
            self.assertEqual(run(digest="0"*64).returncode,2)
            self.assertEqual(plan.read_bytes(),raw)


if __name__=="__main__":
    unittest.main()
