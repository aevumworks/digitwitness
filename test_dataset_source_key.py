import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from dataset_source_key import capture, validate
from dataset_source_key_trial import replay


def plan(files):
    return {"loader":"jsonl/1","configuration":"demo","split":"test",
            "recipe_sha256":"0"*64,"files":files}


class DatasetSourceKeyTests(unittest.TestCase):
    def test_actual_controls(self):
        a=json.loads(Path(__file__).with_name("dataset-source-key-observed.json").read_text())
        self.assertEqual(replay(),a)
        self.assertEqual(len(a["cases"]),36)
        for c in a["cases"]:
            self.assertEqual(c["matched"],c["mode"] in ("relocation","mtime_only","content_restore"))

    def test_bad_roster(self):
        for names in ([],["/x"],["../x"],["a/../x"],["a\\b"],["a//b"],["x","x"],
                      ["C:x"],["a."],["CON"],["COM1.txt"],["x?y"],["a "],["x\x01y"]):
            with self.subTest(names=names),self.assertRaises(ValueError):
                validate(plan(names))
        p=plan(["x"]);p["recipe_sha256"]="123"
        with self.assertRaises(ValueError):
            validate(p)

    def test_missing_and_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"folder").mkdir()
            for name in ("missing","folder"):
                with self.assertRaises((ValueError,OSError)):
                    capture(root,plan([name]))

    def test_unicode_and_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); data=root/"数据 set.jsonl"
            data.write_bytes(b'{"id":1}\n')
            p=root/"plan.json";p.write_bytes(json.dumps(plan([data.name])).encode())
            pin=hashlib.sha256(p.read_bytes()).hexdigest()
            first=capture(root,plan([data.name]))
            before=data.read_bytes(),p.read_bytes()
            for expected,digest,code in ((first["key_sha256"],pin,0),("0"*64,pin,1),("0"*64,"0"*64,2)):
                r=subprocess.run([sys.executable,"-S","-B","dataset_source_key.py",str(root),str(p),
                                  "--require-plan-sha256",digest,"--expected-key",expected],capture_output=True)
                self.assertEqual(r.returncode,code,r.stderr)
                self.assertEqual((data.read_bytes(),p.read_bytes()),before)
            data.write_bytes(b'{"id":2}\n')
            self.assertNotEqual(capture(root,plan([data.name]))["key_sha256"],first["key_sha256"])
