import csv
import hashlib
import io
import itertools
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from rolling_integer_receipt import expected,review

def encode(header,rows):
    buf=io.StringIO(newline="");w=csv.writer(buf,lineterminator="\n");w.writerow(header);w.writerows(rows)
    return buf.getvalue().encode()
def source(t,v):return encode(["id","timestamp_ns","value"],[(f"e{i}",x,y) for i,(x,y) in enumerate(zip(t,v))])
def candidate(items):return encode(["id","window_count","window_sum"],[(k,*v) for k,v in items])
class RollingReceiptTests(unittest.TestCase):
    def test_independent_exhaustive_exact_windows(self):
        for t in itertools.combinations_with_replacement(range(4),4):
            for v in itertools.product((-2,0,3),repeat=4):
                s=source(t,v)
                for w in range(1,5):
                    oracle={}
                    for i,x in enumerate(t):
                        values=[v[j] for j in range(i+1) if x-w<t[j]<=x]
                        oracle[f"e{i}"]=(len(values),sum(values))
                    self.assertEqual(expected(s,w),oracle)
    def test_cli_order_repeat_missing_and_integral_precision(self):
        ts=[-10,-9,-9,-8,0]+list(range(1,9996));vs=[(-1)**i*(2**70+i) for i in range(len(ts))]
        s=source(ts,vs);a=expected(s,2);pin=hashlib.sha256(s).hexdigest()
        with TemporaryDirectory() as d:
            p=Path(d)/"source.csv";q=Path(d)/"delivery.csv";p.write_bytes(s)
            cmd=[sys.executable,"-S","-B","-m","rolling_integer_receipt",str(p),str(q),"--require-source-sha256",pin,"--window-ns","2"]
            items=list(a.items());q.write_bytes(candidate(reversed(items)))
            orig=q.read_bytes();r=subprocess.run(cmd,capture_output=True,timeout=15);self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(q.read_bytes(),orig)
            q.write_bytes(candidate([*items[:-1],("extra",(1,0))]))
            r=review(s,q.read_bytes(),pin,2);self.assertEqual(r["unexpected_rows"],1);self.assertEqual(r["missing_row_ordinals"],[len(ts)-1])
            q.write_bytes(candidate([(items[0][0],(items[0][1][0],items[0][1][1]+1)),*items[1:]]))
            self.assertEqual(subprocess.run(cmd,capture_output=True,timeout=15).returncode,1)
            for bad in [b"id,timestamp_ns,value\na,2,1\nb,1,1\n",b"id,timestamp_ns,value\na,1,1\na,1,1\n"]:
                p.write_bytes(bad);self.assertEqual(subprocess.run(cmd,capture_output=True,timeout=15).returncode,2)
                with self.assertRaises(ValueError):expected(bad,2)
