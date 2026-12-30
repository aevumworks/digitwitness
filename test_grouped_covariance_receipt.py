from fractions import Fraction
import hashlib
import itertools
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from grouped_covariance_receipt import expected,review
from test_rolling_integer_receipt import encode

def source(rows):return encode(["id","group","x","y"],rows)
def candidate(items):
    return encode(["id","group","cov_num","cov_den"],[(i,g,v.numerator if v is not None else r"\N",v.denominator if v is not None else r"\N") for (g,i),v in items])

class CovarianceReceiptTests(unittest.TestCase):
    def test_exact_covariance_against_independent_centered_oracle(self):
        for groups in itertools.product(("a","b"),repeat=4):
            for values in itertools.product((-2,3),repeat=4):
                rows=[(str(i),g,values[i],values[-i-1]+i) for i,g in enumerate(groups)]
                data=source(rows)
                for n in (2,3,4):
                    oracle={}
                    for i,(key,g,*_) in enumerate(rows):
                        q=[(x,y) for _,group,x,y in rows[:i+1] if group==g][-n:]
                        if len(q)<n:oracle[g,key]=None;continue
                        mx=sum(Fraction(x,n) for x,y in q);my=sum(Fraction(y,n) for x,y in q)
                        oracle[g,key]=sum((x-mx)*(y-my) for x,y in q)/(n-1)
                    self.assertEqual(expected(data,n),oracle)
    def test_cli_id_binding_null_placeholders_and_large_integer(self):
        rows=[(str(i),"a" if i%2 else "b",2**70+i,2**70-i) for i in range(10000)]
        data=source(rows);pin=hashlib.sha256(data).hexdigest();items=list(expected(data,2).items())
        with TemporaryDirectory() as tmp:
            a=Path(tmp)/"a.csv";b=Path(tmp)/"b.csv";a.write_bytes(data)
            cmd=[sys.executable,"-S","-B","-m","grouped_covariance_receipt",str(a),str(b),"--require-source-sha256",pin,"--window","2"]
            b.write_bytes(candidate(reversed(items)));before=b.read_bytes()
            self.assertEqual(subprocess.run(cmd,capture_output=True,timeout=15).returncode,0)
            self.assertEqual(b.read_bytes(),before)
            b.write_bytes(candidate([*items,(("a","0"),None)]))
            self.assertEqual(subprocess.run(cmd,capture_output=True,timeout=15).returncode,1)
            self.assertEqual(subprocess.run(cmd+["--allow-null-cross-group"],capture_output=True,timeout=15).returncode,0)
            b.write_bytes(candidate([*items,(("a","0"),Fraction(1))]))
            r=review(data,b.read_bytes(),pin,2,True);self.assertEqual(r["cross_group_nonnull_rows"],1);self.assertFalse(r["matched"])
            b.write_bytes(candidate([*items,(("a","unknown"),None)]))
            self.assertFalse(review(data,b.read_bytes(),pin,2,True)["matched"])

    def test_shuffled_report_and_cross_group_placeholders(self):
        import random
        rng=random.Random(1940)
        data=source([(str(i),str(i%3),i,i*2) for i in range(36)])
        pin=hashlib.sha256(data).hexdigest()
        target=expected(data,3)
        for _ in range(32):
            items=[(p,v) for p,v in target.items() if rng.random()>.2]
            items=[(p,Fraction(12345) if rng.random()<.2 else v) for p,v in items]
            items += [(("1","0"),None),(("2","0"),Fraction(1)),(("unknown","0"),None)]
            rng.shuffle(items)
            delivered=dict(items)
            missing=[i for i,p in enumerate(target) if p not in delivered]
            different=[i for i,(p,v) in enumerate(target.items()) if p in delivered and delivered[p]!=v]
            for allow in (False,True):
                r=review(data,candidate(items),pin,3,allow)
                self.assertEqual(r["missing_row_ordinals"],missing)
                self.assertEqual(r["different_row_ordinals"],different)
                self.assertEqual(r["cross_group_null_placeholders"],1)
                self.assertEqual(r["cross_group_nonnull_rows"],1)
                self.assertEqual(r["unexpected_rows"],2 if allow else 3)
                self.assertFalse(r["matched"])
            for repeated in (items[0],(("x","missing"),None)):
                dup=items+[repeated,repeated]
                with self.assertRaises(ValueError):review(data,candidate(dup),pin,3,True)
