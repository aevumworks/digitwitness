"""Native file tests explicitly selected by the pinned PyArrow matrix."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from fixed_byte_parquet import inspect

HERE=Path(__file__).resolve().parent
EX=HERE/"examples/fixed-byte-parquet"

class NativeFixedByteParquetTests(unittest.TestCase):
    def test_actual_files(self):
        raw=(EX/"plan.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"228afb2a835850647cc6a434ac3c31bbcd5368a2b0fca3613c714db1cf823a65")
        plan=json.loads(raw)
        self.assertTrue(inspect(plan,EX/"fixed.parquet")["matched"])
        wrong=inspect(plan,EX/"inferred.parquet")
        self.assertFalse(wrong["matched"])
        self.assertFalse(wrong["width_matches"])
        self.assertIn("r1",wrong["wrong"])

    def test_cli_read_only(self):
        raw=(EX/"plan.json").read_bytes()
        pin=hashlib.sha256(raw).hexdigest()
        for name,code in (("fixed.parquet",0),("inferred.parquet",1)):
            source=EX/name
            prior=source.read_bytes()
            command=[sys.executable,"-B",str(HERE/"fixed_byte_parquet.py"),str(EX/"plan.json"),str(source),"--plan-sha256",pin]
            result=subprocess.run(command,capture_output=True,timeout=20)
            self.assertEqual(result.returncode,code,result.stderr.decode())
            self.assertEqual(json.loads(result.stdout)["matched"],code==0)
            self.assertEqual(source.read_bytes(),prior)
            command[-1]="0"*64
            self.assertEqual(subprocess.run(command,capture_output=True,timeout=20).returncode,2)
            self.assertEqual(source.read_bytes(),prior)
            self.assertEqual((EX/"plan.json").read_bytes(),raw)
