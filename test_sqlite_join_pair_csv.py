"""Native SQLite → CSV → exact join-pair acceptance, no user data or inference."""
import csv
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing

ROOT=Path(__file__).resolve().parent
CLI=ROOT/"sqlite-join-pair-csv.py"


class CsvPairTests(unittest.TestCase):
    def test_actual_sqlite_csv_delivery(self):
        with tempfile.TemporaryDirectory() as tmp,closing(sqlite3.connect(":memory:")) as db:
            root=Path(tmp)
            left=[("00017","A"),("00018","B "),("中,文\n标识","C")]
            right=[("9007199254740993","a"),("9007199254740994","B"),('引号"值',"C")]
            db.executescript("CREATE TABLE l(row_id TEXT PRIMARY KEY, code TEXT COLLATE NOCASE);"
                             "CREATE TABLE r(row_id TEXT PRIMARY KEY, code TEXT COLLATE RTRIM);")
            db.executemany("INSERT INTO l VALUES(?,?)",left);db.executemany("INSERT INTO r VALUES(?,?)",right)
            approved=[(left[0][0],right[0][0]),(left[2][0],right[2][0])]
            expected=root/"approved.csv"
            def export(path,rows,reverse_header=False):
                with path.open("w",encoding="utf-8-sig",newline="") as f:
                    w=csv.writer(f,lineterminator="\r\n")
                    if reverse_header:
                        w.writerow(["right_id","left_id","note"])
                        w.writerows((r,l,"fictional") for l,r in rows)
                    else:
                        w.writerow(["left_id","right_id","note"])
                        w.writerows((l,r,"fictional") for l,r in rows)
            export(expected,approved)
            pin=hashlib.sha256(expected.read_bytes()).hexdigest()
            good=db.execute("SELECT l.row_id,r.row_id FROM l JOIN r ON l.code=r.code ORDER BY l.row_id").fetchall()
            wrong=db.execute("SELECT l.row_id,r.row_id FROM l JOIN r ON r.code=l.code ORDER BY l.row_id").fetchall()
            self.assertEqual(len(good),len(wrong))
            cases=[("good",good,False,0),("swapped_columns",good,True,0),
                   ("wrong_relation",wrong,False,1),("duplicate",[good[0],good[0]],False,1),
                   ("lost_leading_zero",[(good[0][0].lstrip("0"),good[0][1]),good[1]],False,1)]
            for name,rows,reverse,status in cases:
                p=root/(name+".csv");export(p,rows,reverse)
                before=(expected.read_bytes(),p.read_bytes())
                run=subprocess.run([sys.executable,"-S","-B",str(CLI),str(expected),str(p),
                                    "--require-approved-sha256",pin],capture_output=True,timeout=15)
                self.assertEqual(run.returncode,status,run.stderr)
                result=json.loads(run.stdout)
                self.assertEqual(result["matches"],status==0)
                self.assertEqual(result["approvedRows"],2)
                self.assertEqual(result["observedRows"],2)
                self.assertEqual(result["approvedCsvSha256"],pin)
                self.assertEqual(result["observedCsvSha256"],hashlib.sha256(before[1]).hexdigest())
                self.assertEqual(before,(expected.read_bytes(),p.read_bytes()))
                self.assertNotIn(b"9007199254740993",run.stdout)
            # Explicit custom column labels preserve literal order too.
            a=root/"custom-approved.csv";b=root/"custom-observed.csv"
            for path,order in ((a,[0,1]),(b,[1,0])):
                with path.open("w",encoding="utf8",newline="") as f:
                    w=csv.writer(f)
                    w.writerow([["source_id","target_id"][i] for i in order])
                    w.writerows([row[i] for i in order] for row in approved)
            result=subprocess.run([sys.executable,"-S","-B",str(CLI),str(a),str(b),
                                   "--left-column","source_id","--right-column","target_id"],
                                  capture_output=True,timeout=15)
            self.assertEqual(result.returncode,0,result.stderr)
            print("Native SQLite CSV: 5 equal-count cases plus custom columns; changed relation, duplicate, and leading-zero loss rejected")

    def test_invalid_shape_or_pin_returns_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/"approved.csv";b=Path(tmp)/"observed.csv"
            a.write_bytes(b"left_id,right_id\n001,002\n")
            for raw in (b"left_id,left_id,right_id\n1,2,3\n",b"left_id,right_id\n1\n",
                        b"left_id,right_id\n,2\n",b'left_id,right_id\n"unfinished,2\n',
                        b"left_id,right_id\n1,\xff\n"):
                b.write_bytes(raw)
                r=subprocess.run([sys.executable,"-S","-B",str(CLI),str(a),str(b)],
                                 capture_output=True,timeout=15)
                self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b"")
            b.write_bytes(a.read_bytes())
            r=subprocess.run([sys.executable,"-S","-B",str(CLI),str(a),str(b),
                              "--require-approved-sha256","0"*64],capture_output=True,timeout=15)
            self.assertEqual(r.returncode,2)


if __name__=="__main__":unittest.main()
