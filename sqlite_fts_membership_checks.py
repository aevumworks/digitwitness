import sqlite3,tempfile,unittest
from pathlib import Path
from sqlite_fts_membership import audit,digest
from sqlite_fts_membership_native import create
class FtsTests(unittest.TestCase):
    def test_reordered(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"data.db";create(p,"reordered");pin=digest(p)
            r=audit(p,pin)
            self.assertFalse(r["accepted"]);self.assertEqual(r["affected_rows"],[1]);self.assertEqual(digest(p),pin)
    def test_wrong_pin_and_sidecar(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"data.db";create(p,"baseline");pin=digest(p)
            with self.assertRaises(ValueError):audit(p,"0"*64)
            (Path(str(p)+"-wal")).write_bytes(b"")
            with self.assertRaises(ValueError):audit(p,pin)
    def test_normalized(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"data.db";create(p,"same-normalized");self.assertTrue(audit(p,digest(p))["accepted"])
    def test_schema(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"other.db";c=sqlite3.connect(p);c.execute("CREATE TABLE docs(id INTEGER PRIMARY KEY,title TEXT,body TEXT)");c.commit();c.close()
            with self.assertRaises(ValueError):audit(p,digest(p))
if __name__=="__main__":unittest.main()
