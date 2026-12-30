import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from json_enum_receipt import review
from json_enum_replay import SOURCE,POINTERS,replay


class EnumReceiptTests(unittest.TestCase):
    def test_exact_selected_arrays_and_type(self):
        pin=hashlib.sha256(SOURCE).hexdigest()
        self.assertTrue(review(SOURCE,SOURCE,pin,POINTERS)["matched"])
        equivalent=SOURCE.replace(b"42.00",b"4.2e1")
        self.assertTrue(review(SOURCE,equivalent,pin,POINTERS)["matched"])
        changed=SOURCE.replace(b"9007199254740993,",b"9007199254740992,",1)
        self.assertEqual(review(SOURCE,changed,pin,POINTERS)["arrays"][0]["changed_indices"],[2])
        changed=SOURCE.replace(b"true,null",b"1,null")
        self.assertEqual(review(SOURCE,changed,pin,POINTERS)["arrays"][0]["changed_indices"],[7])
        self.assertEqual(review(SOURCE,b'{}',pin,POINTERS)["arrays"][0]["status"],"unavailable")
        with self.assertRaises(ValueError):review(SOURCE,SOURCE,"0"*64,POINTERS)
        with self.assertRaises(ValueError):review(SOURCE,SOURCE,pin,["/bad~2"])

    @unittest.skipUnless(shutil.which("node"),"native Node")
    def test_native_roundtrip(self):
        result=replay()["cases"]
        self.assertEqual(result["ordinary"]["arrays"][0]["changed_indices"],[2,3,4])
        self.assertEqual(result["ordinary"]["arrays"][1]["changed_indices"],[0,1,2])
        self.assertTrue(result["source_numbers"]["matched"])

    def test_optimized_cli_read_only(self):
        with tempfile.TemporaryDirectory() as t:
            a,b=Path(t)/"原始.json",Path(t)/"received.json"
            a.write_bytes(SOURCE);b.write_bytes(SOURCE)
            cmd=[sys.executable,"-O","-S","-B",str(Path(__file__).with_name("json_enum_receipt.py")),
                 str(a),str(b),"--require-approved-sha256",hashlib.sha256(SOURCE).hexdigest()]
            for p in POINTERS:cmd.extend(["--pointer",p])
            r=subprocess.run(cmd,capture_output=True,timeout=10)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertTrue(json.loads(r.stdout)["matched"])
            self.assertEqual(a.read_bytes(),b.read_bytes())
