import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from datetime import datetime

import instant_receipt


class InstantReceiptTests(unittest.TestCase):
    A = b"id,timestamp\na,2025-11-02T01:30:00-04:00\nb,2025-11-02T01:30:00-05:00\n"

    def test_cli(self):
        with TemporaryDirectory() as temp:
            p = Path(temp)
            a, b = p / "a.csv", p / "b.csv"
            a.write_bytes(self.A)
            cmd = [sys.executable, "-S", "-B", str(Path(__file__).with_name("instant_receipt.py")),
                   str(a), str(b), "--require-approved-sha256", hashlib.sha256(self.A).hexdigest()]
            for observed, code, counts in [
                (b"id,timestamp\nb,2025-11-02T06:30:00Z\na,2025-11-02T05:30:00Z\n", 0, (0,0,0)),
                (b"id,timestamp\na,2025-11-02T01:30:00-04:00\nb,2025-11-02T01:30:00-04:00\n", 1, (0,0,1)),
                (b"id,timestamp\na,2025-11-02T01:30:00-04:00\n", 1, (1,0,0)),
                (b"id,timestamp\na,2025-11-02T01:30:00-04:00\nz,2025-11-02T06:30:00Z\n", 1, (1,1,0)),
                (b"id,timestamp\na,2025-11-02T01:30:00\n", 2, None),
                (b"id,timestamp\na,2025-11-02T01:30:00-00:00\n", 2, None),
                (b"id,timestamp\na,2025-11-02T05:30:00.0000001Z\n", 2, None),
                (self.A + b"a,2025-11-02T05:30:00Z\n", 2, None),
            ]:
                with self.subTest(observed=observed):
                    b.write_bytes(observed)
                    q = subprocess.run(cmd, capture_output=True, timeout=10)
                    self.assertEqual(q.returncode, code)
                    if counts is not None:
                        r = json.loads(q.stdout)
                        self.assertEqual((r["missing"],r["unexpected"],r["changed_instant"]),counts)
            self.assertEqual(a.read_bytes(),self.A)
            q = subprocess.run(cmd[:-1]+["0"*64],capture_output=True,timeout=10)
            self.assertEqual(q.returncode,2)

    def test_microsecond_exactness(self):
        a = b"id,timestamp\nx,2025-01-01T00:00:00.000001Z\n"
        b = a.replace(b".000001",b".000002")
        r = instant_receipt.review(a,b,hashlib.sha256(a).hexdigest())
        self.assertEqual(r["changed_instant"],1)


if __name__ == "__main__":
    unittest.main()
