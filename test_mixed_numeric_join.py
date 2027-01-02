import hashlib
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from fractions import Fraction

import mixed_numeric_join as m

SCRIPT=Path(m.__file__)


def plan(a,b,how="left"):
    return dict(left=[dict(id=f"l{i}",key=x) for i,x in enumerate(a)],
                right=[dict(id=f"r{j}",key=y.hex()) for j,y in enumerate(b)],how=how)


class MixedJoin(unittest.TestCase):
    def test_exhaustive_oracle(self):
        r=random.Random(42)
        for _ in range(300):
            base=r.choice([0,2**52,2**53,2**60,2**62,-2**62])
            a=[base+r.randrange(-10,11) for _ in range(r.randrange(15))]
            b=[float(base+r.randrange(-10,11)) for _ in range(r.randrange(12))]
            for how in ("left","inner"):
                want=[]
                for i,x in enumerate(a):
                    matches=[j for j,y in enumerate(b) if Fraction(x)==Fraction(y)]
                    want.extend([f"l{i}",f"r{j}"] for j in matches)
                    if not matches and how=="left":
                        want.append([f"l{i}",None])
                self.assertTrue(m.review(plan(a,b,how),want)["accepted"])

    def test_boundary_and_refusals(self):
        p=plan([2**53,2**53+1,0,-1], [float(2**53),-0.,0.,-.5,-1.,5e-324])
        want=[["l0","r0"],["l1",None],["l2","r1"],["l2","r2"],["l3","r4"]]
        self.assertTrue(m.review(p,want)["accepted"])
        wrong=[x[:] for x in want];wrong[1][1]="r0"
        r=m.review(p,wrong)
        self.assertFalse(r["accepted"])
        self.assertEqual((r["missing"],r["extra"]),(1,1))
        for x in ("nan","inf","0x1p+0","1.0","0x1.0000000000000p+9999"):
            with self.assertRaises((ValueError,OverflowError)):
                m.exact_key(x,"float")
        for x in (True,2**63,1.0):
            with self.assertRaises(ValueError):
                m.exact_key(x,"int")
        p["left"][1]["id"]="l0"
        with self.assertRaises(ValueError):
            list(m.pairs(p))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            d=Path(directory);p=d/"plan.json";o=d/"observed.json"
            p.write_text(json.dumps(plan([2**53,2**53+1],[float(2**53)])))
            pin=hashlib.sha256(p.read_bytes()).hexdigest()
            cmd=[sys.executable,"-I","-S",str(SCRIPT),str(p),str(o),"--plan-sha256",pin]
            for rows,code in (([["l0","r0"],["l1",None]],0),([["l0","r0"],["l1","r0"]],1)):
                o.write_text(json.dumps(rows))
                before=(p.read_bytes(),o.read_bytes())
                self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,code)
                self.assertEqual(before,(p.read_bytes(),o.read_bytes()))
            self.assertEqual(subprocess.run(cmd[:-1]+["0"*64],capture_output=True).returncode,2)
