import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from arrow_interval_exact import review, validate

class IntervalReceiptTests(unittest.TestCase):
    def test_literal_fields_and_type_identity(self):
        a={"type":"month_day_nano_interval","rows":[["1","0","0"],["0","30","0"],None,["0","0","9223372036854775807"]]}
        self.assertTrue(review(a,a)["matched"])
        b={**a,"rows":[["0","30","0"],["0","30","0"],None,["0","0","9223372036854775807"]]}
        self.assertEqual(review(a,b)["first_different_rows"],[0])
        with self.assertRaises(ValueError):validate({**a,"rows":[["0","0",9223372036854775807]]})
        with self.assertRaises(ValueError):validate({**a,"rows":[["0","0","9223372036854775808"]]})
        with self.assertRaises(ValueError):validate({"type":"month_interval","rows":[["2147483648"]]})
        with self.assertRaises(ValueError):validate({"type":"day_time_interval","rows":[["1","-0"]]})
        self.assertFalse(review({"type":"month_interval","rows":[None]},{"type":"day_time_interval","rows":[None]})["type_matches"])

    def test_cli_pin_and_null_vs_zero(self):
        a={"type":"day_time_interval","rows":[None,["0","0"],["0","-1"]]}
        with tempfile.TemporaryDirectory() as directory:
            p,q=Path(directory)/"a",Path(directory)/"b"
            p.write_text(json.dumps(a),encoding="utf8")
            pin=hashlib.sha256(p.read_bytes()).hexdigest()
            cmd=[sys.executable,"-S","-B","arrow_interval_exact.py",str(p),str(q),"--require-approved-sha256"]
            for observed,status in ((a,0),({**a,"rows":[["0","0"],["0","0"],["0","-1"]]},1)):
                q.write_text(json.dumps(observed),encoding="utf8")
                self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,status)
            self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True).returncode,2)
