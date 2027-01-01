import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from column_slice_receipt import expected_columns,receipt

class SliceTests(unittest.TestCase):
    def test_inclusive_oracle(self):
        names=["a","B","销售","c","é","𠀀","last"]
        for step in (-3,-2,-1,1,2,3):
            ordered=names if step>0 else names[::-1]
            for start in [None]+names:
                for stop in [None]+names:
                    a=ordered.index(start) if start is not None else 0
                    b=ordered.index(stop) if stop is not None else len(ordered)-1
                    want=ordered[a:b+1][::abs(step)]
                    self.assertEqual(expected_columns(names,start,stop,step),want)
        self.assertEqual(expected_columns(names,"B","B",-1),["B"])
        self.assertFalse(receipt(names,"c","a",-1,["c","a","B","销售"])["matched"])
    def test_cli_source_and_order(self):
        with tempfile.TemporaryDirectory() as directory:
            d=Path(directory);p=d/"source.csv";q=d/"delivered.csv"
            p.write_text("a,B,销售,c\n1,2,3,4\n",encoding="utf-8")
            before=p.read_bytes()
            args=[sys.executable,"-S","-B","column_slice_receipt.py",str(p),str(q),"--start","c","--stop","a","--step","-1"]
            for header,status in (("c,销售,B,a",0),("c,销售",1),("c,c",2)):
                q.write_text(header+"\n",encoding="utf-8")
                b=q.read_bytes();r=subprocess.run(args,capture_output=True,text=True,timeout=10)
                self.assertEqual(r.returncode,status,r.stderr)
                self.assertEqual(q.read_bytes(),b)
            self.assertEqual(p.read_bytes(),before)
    def test_invalid_endpoints_and_zero(self):
        with self.assertRaises(ValueError):expected_columns(["a"],"a","missing",-1)
        with self.assertRaises(ValueError):expected_columns(["a"],None,None,0)
