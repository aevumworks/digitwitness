import csv
import hashlib
import itertools
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from csv_left_join_pairs import produce
from csv_left_join_review import compare


class JoinPairs(unittest.TestCase):
    def test_independent_receipt_and_actual_cli(self):
        null="<NULL>"
        vals=[null,"","001","1","海,风","north\nsouth"]
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);left=root/"左 表.csv";right=root/"右 表.csv";out=root/"result.csv"
            def save(path,ident,rows):
                with path.open("w",encoding="utf8",newline="") as f:
                    w=csv.writer(f);w.writerow([ident,"k","n"]);w.writerows(rows)
                return hashlib.sha256(path.read_bytes()).hexdigest()
            l=[[f"L{i}",a,b] for i,(a,b) in enumerate(itertools.product(vals,[null,"q"]))]
            r=[[f"R{i}",a,b] for i,(a,b) in enumerate(itertools.product(vals[::2],[null,"q"]))]
            r.append(["dup\rrow",*r[0][1:]])
            for order in (False,True):
                lp=save(left,"left_id",l[::-1] if order else l)
                rp=save(right,"right_id",r[::-1] if order else r)
                for match,inner in itertools.product((False,True),repeat=2):
                    opts=dict(left_pin=lp,right_pin=rp,left_id="left_id",right_id="right_id",
                              keys=["k","n"],null_token=null,match_nulls=match,inner=inner)
                    raw=produce(left,right,**opts);out.write_bytes(raw)
                    result=compare(left,right,out,**opts)
                    self.assertTrue(result["accepted"])
                    cmd=[sys.executable,"-S","-B",str(Path(__file__).with_name("csv_left_join_pairs.py")),str(left),str(right),
                         "--left-sha256",lp,"--right-sha256",rp,"--key","k","--key","n","--null-token",null,
                         "--null-policy","match" if match else "never"]+(["--inner"] if inner else [])
                    completed=subprocess.run(cmd,capture_output=True,timeout=20)
                    self.assertEqual((completed.returncode,completed.stdout),(0,raw))
                    cmd[7]="0"*64
                    wrong=subprocess.run(cmd,capture_output=True,timeout=20)
                    self.assertEqual((wrong.returncode,wrong.stdout),(2,b""))
                self.assertEqual(hashlib.sha256(left.read_bytes()).hexdigest(),lp)
                self.assertEqual(hashlib.sha256(right.read_bytes()).hexdigest(),rp)

    def test_fanout_refused_without_partial_output(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/"a.csv";b=Path(d)/"b.csv"
            a.write_text("left_id,k\n"+"".join(f"l{i},x\n" for i in range(400)))
            b.write_text("right_id,k\n"+"".join(f"r{i},x\n" for i in range(400)))
            pin=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
            cmd=[sys.executable,"-S","-B",str(Path(__file__).with_name("csv_left_join_pairs.py")),str(a),str(b),
                 "--left-sha256",pin(a),"--right-sha256",pin(b),"--key","k","--null-token","<NULL>","--null-policy","match"]
            run=subprocess.run(cmd,capture_output=True,timeout=20)
            self.assertEqual((run.returncode,run.stdout),(2,b""))
