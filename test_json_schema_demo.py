import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT=Path(__file__).resolve().parent
PIN="efa227b621fcd6aee9270a0ac5b916fdb2f567ab7370e1a72d6ca8f2bba997b5"

class JsonSchemaDemoTests(unittest.TestCase):
    def test_captured_delivery_archive(self):
        p=ROOT/"examples/json-schema-demo/actual-json-schema.zip"
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),PIN)
        with tempfile.TemporaryDirectory(prefix="JSONL delivery ") as tmp,zipfile.ZipFile(p) as z:
            wanted={f"source/record-{n:02d}.jsonl" for n in range(33)}|{"approved.json","sampled.json","full.json","explicit.json","README.md","LICENSE","json_schema_roster.py","verify_json_schema_demo.py"}
            self.assertEqual(set(z.namelist()),wanted)
            self.assertEqual(len(z.namelist()),len(wanted))
            for name in ("json_schema_roster.py","verify_json_schema_demo.py","LICENSE"):
                self.assertEqual(z.read(name),(ROOT/name).read_bytes())
            z.extractall(tmp)
            r=subprocess.run([sys.executable,"-S","-B",str(Path(tmp)/"verify_json_schema_demo.py")],capture_output=True,timeout=30)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertIn(b"sampled REJECT (missing extra) 33/33 rows",r.stdout)
            self.assertIn(b"full PASS 33/33 rows",r.stdout)
            self.assertIn(b"explicit PASS 33/33 rows",r.stdout)
