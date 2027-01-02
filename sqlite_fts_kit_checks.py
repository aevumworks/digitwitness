"""Detached public portable demo: audit, rebuild, read back search, refusal paths."""
import hashlib,json,sqlite3,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).parent/"fts-kit-demo"
PIN="acc2ba0e0f1912f8deeee20b65cde333e4a57889994df4cbeefa69ce3c40098d"
KIT="91abbba81c738f4f3be14a56c3f18ec781dfc0e72cba22bf2288ff927b4cb728"
def filehash(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def query(p):
    c=sqlite3.connect(p.resolve().as_uri()+"?mode=ro",uri=True)
    try:return [c.execute("SELECT rowid FROM search WHERE search MATCH ? ORDER BY rowid",(q,)).fetchall() for q in ('"three four"','"one two"')]
    finally:c.close()

class KitTests(unittest.TestCase):
    def test_detached(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            for name in ("fts-kit.pyz","stale.db"):(d/name).write_bytes((ROOT/name).read_bytes())
            self.assertEqual(filehash(d/"stale.db"),PIN);self.assertEqual(filehash(d/"fts-kit.pyz"),KIT)
            def call(mode,*paths,pin=PIN):
                r=subprocess.run([sys.executable,"-I","-S","fts-kit.pyz",mode,*paths,"--sha256",pin],cwd=d,capture_output=True)
                return r.returncode,json.loads(r.stdout)
            code,before=call("audit","stale.db")
            self.assertEqual(code,1);self.assertEqual((before["expected_occurrences"],before["observed_occurrences"],before["affected_rows"]),(13,13,[1,2]))
            self.assertEqual(query(d/"stale.db"),[[(2,)],[(1,)]])
            code,repaired=call("rebuild","stale.db","repaired.db")
            self.assertEqual(code,0);self.assertTrue(repaired["content_and_schema_preserved"])
            newpin=repaired["new_sha256"];self.assertEqual(filehash(d/"repaired.db"),newpin)
            self.assertEqual(call("audit","repaired.db",pin=newpin)[0],0)
            self.assertEqual(query(d/"repaired.db"),[[(1,)],[(2,)]])
            self.assertEqual(call("rebuild","stale.db","repaired.db")[0],2)
            self.assertEqual(filehash(d/"repaired.db"),newpin)
            self.assertEqual(call("rebuild","stale.db","wrong.db",pin="0"*64)[0],2)
            self.assertFalse((d/"wrong.db").exists())
            self.assertEqual(call("rebuild","stale.db","stale.db")[0],2)
            self.assertEqual(filehash(d/"stale.db"),PIN)
if __name__=="__main__":unittest.main()
