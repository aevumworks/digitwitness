import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from string_tensor_receipt import review


class StringTensorTests(unittest.TestCase):
    def test_exact_shape_and_literals(self):
        approved={"shape":[2,2],"values":["0001","中文😀","é",""]}
        self.assertTrue(review(approved,approved)["matched"])
        for shape,values in (([4],approved["values"]),([2,2],["1","中文😀","é",""]),
                             ([2,2],["0001","中","é",""]),([2,2],["0001","中文😀","e\u0301",""]),
                             ([2,2],["0001","中文😀","é",0])):
            self.assertFalse(review(approved,{"shape":shape,"values":values})["matched"])
        r=review(approved,{"shape":[2,2],"values":["0001","中文😀","é",0]})
        self.assertEqual(r["non_string_elements"],1);self.assertEqual(r["first_different_flat_positions"],[3])
        self.assertTrue(review({"shape":[],"values":["scalar"]},{"shape":[],"values":["scalar"]})["matched"])
    def test_invalid_tensor(self):
        with self.assertRaises(ValueError):review({"shape":[1],"values":[0]},{"shape":[1],"values":["0"]})
        with self.assertRaises(ValueError):review({"shape":[2],"values":["x"]},{"shape":[1],"values":["x"]})
        with self.assertRaises(ValueError):review({"shape":[True],"values":["x"]},{"shape":[1],"values":["x"]})
    def test_cli_pinned_and_read_only(self):
        raw=json.dumps({"shape":[1],"values":["0001"]}).encode()
        with TemporaryDirectory() as td:
            p,q=Path(td)/"expected.json",Path(td)/"observed.json"
            p.write_bytes(raw);q.write_bytes(raw)
            command=[sys.executable,"-S","-B",str(Path(__file__).with_name("string_tensor_receipt.py")),str(p),str(q),"--expected-sha256",hashlib.sha256(raw).hexdigest()]
            self.assertEqual(subprocess.run(command,capture_output=True).returncode,0)
            changed=json.dumps({"shape":[1],"values":[1]}).encode();q.write_bytes(changed)
            r=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(r.returncode,1);self.assertEqual(json.loads(r.stdout)["non_string_elements"],1)
            self.assertEqual(subprocess.run(command[:-1]+["0"*64],capture_output=True).returncode,2)
            self.assertEqual(p.read_bytes(),raw);self.assertEqual(q.read_bytes(),changed)
if __name__=="__main__":unittest.main()
