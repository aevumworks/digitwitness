from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from sqlite_float_class_receipt import compare,read_plan,classify
from sqlite_float_class_replay import replay,VALUES,PLAN


class FloatClassReceiptTests(unittest.TestCase):
    def test_native_nan_null_and_infinity_boundaries(self):
        r=replay()
        self.assertEqual(r["receipt"]["expected_rows"],7)
        self.assertEqual(r["receipt"]["observed_rows"],7)
        self.assertFalse(r["receipt"]["matches"])
        changes=r["receipt"]["changes"]
        self.assertIn({"id":"nan","expected":"nan","observed":"null"},changes)
        self.assertTrue(all(row in ({"id":"nan","expected":"nan","observed":"null"},
                                    {"id":"negzero","expected":"negative_zero_real","observed":"positive_zero_real"})
                            for row in changes))
        self.assertEqual(r["opposing_infinities_aggregate"],[2,2,None,None,None])
        self.assertEqual(r["finite_or_null_guard"]["nan"],"null")
        self.assertEqual(r["finite_or_null_guard"]["null"],"null")
        self.assertEqual(r["finite_or_null_guard"]["posinf"],"rejected")
        self.assertEqual(r["finite_or_null_guard"]["neginf"],"rejected")
        frozen=json.loads(Path("sqlite-float-class-observed.json").read_text(encoding="utf-8"))
        if r["sqlite"]==frozen["sqlite"]: self.assertEqual(r,frozen)

    def test_readonly_cli_and_invalid_roster(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);path=root/"数字.sqlite";plan=root/"plan.json"
            with closing(sqlite3.connect(path)) as db:
                db.execute("CREATE TABLE t(id TEXT, value REAL) STRICT")
                db.executemany("INSERT INTO t VALUES (?,?)",VALUES.items())
                db.execute("CREATE VIEW shadow AS SELECT * FROM t")
                db.commit()
            before=path.read_bytes()
            cmd=[sys.executable,"-B","sqlite_float_class_receipt.py",str(path),str(plan),
                 "--table","t","--key","id","--column","value"]
            with closing(sqlite3.connect(path)) as db:
                typ,v=db.execute("SELECT typeof(value),value FROM t WHERE id='negzero'").fetchone()
            actual_zero=classify(typ,v)
            self.assertIn(actual_zero,("negative_zero_real","positive_zero_real"))
            for expected,code in ((PLAN,1),(dict(PLAN,nan="null",negzero=actual_zero),0)):
                plan.write_text(json.dumps(expected),encoding="utf-8")
                run=subprocess.run(cmd,capture_output=True)
                self.assertEqual(run.returncode,code,run.stderr)
                self.assertEqual(json.loads(run.stdout),compare(path,expected,"t","id","value"))
            plan.write_text('{"x":"null","x":"integer"}',encoding="utf-8")
            with self.assertRaises(ValueError):read_plan(plan)
            run=subprocess.run(cmd,capture_output=True)
            self.assertEqual(run.returncode,2)
            self.assertEqual(run.stdout,b"")
            for table,key,column in (("shadow","id","value"),("t","id","missing"),("t;DROP","id","value")):
                with self.assertRaises(ValueError):compare(path,PLAN,table,key,column)
            self.assertEqual(before,path.read_bytes())
            with closing(sqlite3.connect(path)) as db:
                db.execute("INSERT INTO t VALUES ('nan',1.0)");db.commit()
            with self.assertRaises(ValueError):compare(path,PLAN,"t","id","value")


if __name__=="__main__":unittest.main()
