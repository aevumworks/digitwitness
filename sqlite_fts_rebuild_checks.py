import os,sqlite3,tempfile,unittest
from pathlib import Path
from sqlite_fts_membership import audit,digest
from sqlite_fts_membership_native import create
from sqlite_fts_rebuild_copy import rebuild,snapshot
class RebuildTests(unittest.TestCase):
    def test_new_copy(self):
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/"src.db";dst=Path(td)/"dst.db";create(src,"same-count-swap");pin=digest(src)
            self.assertFalse(audit(src,pin)["accepted"])
            r=rebuild(src,dst,pin)
            self.assertTrue(r["accepted"]);self.assertTrue(audit(dst,r["new_sha256"])["accepted"])
            self.assertEqual(snapshot(src),snapshot(dst));self.assertEqual(digest(src),pin)
    def test_relative_destination(self):
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/"relative-source.db";create(src,"reordered");pin=digest(src)
            previous=Path.cwd()
            try:
                os.chdir(td)
                r=rebuild(Path("relative-source.db"),Path("relative-out.db"),pin)
                self.assertTrue(audit(Path("relative-out.db"),r["new_sha256"])["accepted"])
                self.assertEqual(digest(src),pin)
            finally:os.chdir(previous)
    def test_existing_and_same_path(self):
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/"src.db";dst=Path(td)/"dst.db";create(src,"baseline");pin=digest(src);dst.write_bytes(b"keep")
            with self.assertRaises(ValueError):rebuild(src,dst,pin)
            with self.assertRaises(ValueError):rebuild(src,src,pin)
            self.assertEqual(dst.read_bytes(),b"keep");self.assertEqual(digest(src),pin)
    def test_extra_table(self):
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/"src.db";dst=Path(td)/"dst.db";create(src,"baseline");c=sqlite3.connect(src);c.execute("CREATE TABLE extra(x)");c.commit();c.close()
            with self.assertRaises(ValueError):rebuild(src,dst,digest(src))
            self.assertFalse(dst.exists())
    def test_destination_sidecar(self):
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/"src.db";dst=Path(td)/"dst.db";create(src,"baseline");Path(str(dst)+"-wal").write_bytes(b"keep")
            with self.assertRaises(ValueError):rebuild(src,dst,digest(src))
            self.assertFalse(dst.exists());self.assertEqual(Path(str(dst)+"-wal").read_bytes(),b"keep")
if __name__=="__main__":unittest.main()
