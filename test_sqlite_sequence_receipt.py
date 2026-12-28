from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from sqlite_sequence_receipt import capture,review,ident

DDL="CREATE TABLE tasks(id INTEGER PRIMARY KEY AUTOINCREMENT, label TEXT NOT NULL)"

class SequenceReceiptTests(unittest.TestCase):
    def test_native_restore_history_independent_of_current_rows(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for history,remaining in ((10,2),(10,0),(0,0)):
                source=root/f"source-{history}-{remaining}.db"
                with closing(sqlite3.connect(source)) as a:
                    a.execute(DDL);a.executemany("INSERT INTO tasks(label) VALUES(?)",[(str(i),) for i in range(history)])
                    a.execute("DELETE FROM tasks WHERE id>?",(remaining,));a.commit()
                    expected=a.execute("SELECT * FROM tasks ORDER BY id").fetchall()
                    snapshot=capture(source,"tasks","id")
                    before=source.read_bytes()
                    for mode in ("backup","dump","schema-and-rows"):
                        dst=root/f"{history}-{remaining}-{mode}.db"
                        with closing(sqlite3.connect(dst)) as b:
                            if mode=="backup":a.backup(b)
                            elif mode=="dump":b.executescript("\n".join(a.iterdump()))
                            else:
                                b.execute(DDL);b.executemany("INSERT INTO tasks VALUES(?,?)",expected);b.commit()
                            self.assertEqual(b.execute("PRAGMA integrity_check").fetchone(),("ok",))
                            self.assertEqual(b.execute("SELECT * FROM tasks ORDER BY id").fetchall(),expected)
                            received=capture(dst,"tasks","id")
                            verdict=review(snapshot,received)
                            good=mode!="schema-and-rows" or history==0
                            self.assertEqual(verdict["matches"],good)
                            self.assertTrue(verdict["same_table_schema"])
                            self.assertTrue(verdict["same_current_key_roster"])
                            # Independent native allocation on a fresh memory clone,
                            # never insert into source or candidate being reviewed.
                            with closing(sqlite3.connect(":memory:")) as probe:
                                b.backup(probe)
                                key=probe.execute("INSERT INTO tasks(label) VALUES('next')").lastrowid
                                self.assertEqual(key,(history if good else remaining)+1)
                            candidate_before=dst.read_bytes()
                            run=subprocess.run([sys.executable,"-S","-B",str(Path(__file__).with_name("sqlite_sequence_receipt.py")),
                                                str(source),str(dst),"--table","tasks","--key","id"],
                                               capture_output=True,text=True,timeout=15)
                            self.assertEqual(run.returncode,int(not good),run.stderr)
                            self.assertEqual(json.loads(run.stdout),verdict)
                            self.assertEqual(dst.read_bytes(),candidate_before)
                    self.assertEqual(source.read_bytes(),before)

    def test_refuse_unrelated_table_and_ambiguous_sequence(self):
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/"a.db"
            with closing(sqlite3.connect(src)) as c:
                c.execute(DDL)
                c.execute("CREATE TABLE other(id INTEGER PRIMARY KEY, x TEXT DEFAULT 'AUTOINCREMENT')")
                c.execute("INSERT INTO tasks(label) VALUES('x')");c.commit()
                with self.assertRaises(ValueError):capture(src,"other","id")
                with self.assertRaises(ValueError):capture(src,"tasks","label")
                c.execute("INSERT INTO sqlite_sequence VALUES('tasks',1)");c.commit()
                with self.assertRaises(ValueError):capture(src,"tasks","id")
                c.execute("DELETE FROM sqlite_sequence WHERE name='tasks'")
                c.execute("INSERT INTO sqlite_sequence VALUES('tasks','invalid')");c.commit()
                with self.assertRaises(ValueError):capture(src,"tasks","id")
