import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from mixed_membership_receipt import SCHEMA, exact_membership, review, sha, expected


def raw(obj):
    return json.dumps(obj, sort_keys=True).encode()


def source(ints, floats):
    return raw({"schema": SCHEMA, "integers": [str(i) for i in ints], "binary64": [f.hex() for f in floats]})


class Tests(unittest.TestCase):
    def test_exact_against_python_numeric_equality(self):
        ints = [0, 1, -1, -(1 << 63), (1 << 63)-1]
        for n in (1 << 53, 1_700_000_000_000_000_000, 1 << 62):
            ints.extend(n+i for i in (-257,-128,-1,0,1,127,256))
            ints.extend(-n+i for i in (-257,-128,-1,0,1,127,256))
        fs = [float(i) for i in ints] + [-0.0, 0.5, -0.5, math.inf, -math.inf, math.nan]
        for f, g in itertools.product(fs, repeat=2):
            self.assertEqual(exact_membership(ints,[f,g]),[x == f or x == g for x in ints])
        integers=range(1_700_000_000_000_000_000,1_700_000_000_000_010_000)
        floats=[float(n) for n in range(integers.start,integers.stop,512)]
        self.assertEqual(exact_membership(integers,floats),[any(x==y for y in floats) for x in integers])

    def test_cli_same_count_wrong_identity_and_malformed(self):
        a=source([2**53, 2**53+1, -1], [float(2**53)])
        pin=sha(a)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"source.json"; q=Path(d)/"mask.json";p.write_bytes(a)
            for mask, code in (([True,False,False],0),([False,True,False],1),([True,True,False],1),([1,False,False],2),([True],2)):
                q.write_bytes(raw({"schema":SCHEMA,"source_sha256":pin,"mask":mask}))
                run=subprocess.run([sys.executable,"-S","-B","-m","mixed_membership_receipt",str(p),str(q),"--require-source-sha256",pin],capture_output=True)
                self.assertEqual(run.returncode,code)
                if code==1 and sum(mask)==1:
                    result=json.loads(run.stdout)
                    self.assertEqual(result["false_positive_ordinals"],[1])
                    self.assertEqual(result["false_negative_ordinals"],[0])
            with self.assertRaises(ValueError):review(a,q.read_bytes(),"0"*64)
        for bad in (b'{"schema":"x","schema":"y"}',raw({"schema":SCHEMA,"integers":[2**53],"binary64":[]}),raw({"schema":SCHEMA,"integers":[str(2**63)],"binary64":[]}),raw({"schema":SCHEMA,"integers":["0"],"binary64":["0.0"]})):
            with self.assertRaises(ValueError):expected(bad)
