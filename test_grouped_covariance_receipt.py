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
