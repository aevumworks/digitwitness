import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT=Path(__file__).resolve().parent


class PortableKit(unittest.TestCase):
    def test_fixed_download(self):
        archive=ROOT/"mixed-numeric-join-kit.zip"
        self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(),
                         "03865c78419657a100869c0bf56a2802cd53ea75341b8ef60cacd0384592eff6")
        with tempfile.TemporaryDirectory() as directory, zipfile.ZipFile(archive) as z:
            d=Path(directory)
            self.assertEqual(set(z.namelist()),{"approved.json","native-pairs.json","README.md",
                                               "LICENSE","mixed_numeric_join.py","mixed_numeric_join_stage.py"})
            for path in ("approved.json","native-pairs.json"):
                self.assertEqual(z.read(path),(ROOT/"mixed-numeric-join-demo"/path).read_bytes())
            for path in ("mixed_numeric_join.py","mixed_numeric_join_stage.py"):
                self.assertEqual(z.read(path),(ROOT/path).read_bytes())
            z.extractall(d)
            before={p.name:p.read_bytes() for p in d.iterdir()}
            pin=hashlib.sha256(before["approved.json"]).hexdigest()
            check=[sys.executable,"-I","-S",str(d/"mixed_numeric_join.py"),str(d/"approved.json")]
            make=[sys.executable,"-S",str(d/"mixed_numeric_join_stage.py"),str(d/"approved.json"),str(d/"new-pairs.json"),"--plan-sha256",pin]
            def run(cmd,expected):
                r=subprocess.run(cmd,cwd=d,capture_output=True)
                self.assertEqual(r.returncode,expected,r.stderr)
            run(check+[str(d/"native-pairs.json"),"--plan-sha256",pin],1)
            run(make,0)
            run(check+[str(d/"new-pairs.json"),"--plan-sha256",pin],0)
            expected=[["L-0001","R-0001"],["L-0002",None],["L-0003","R-0002"]]
            self.assertEqual(json.loads((d/"new-pairs.json").read_bytes()),expected)
            output=(d/"new-pairs.json").read_bytes()
            run(make,2)
            self.assertEqual((d/"new-pairs.json").read_bytes(),output)
            self.assertEqual({n:(d/n).read_bytes() for n in before},before)
