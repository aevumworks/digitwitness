import hashlib
import importlib.util
import json
from pathlib import Path
import unittest
from fixed_byte_parquet import inspect

HERE=Path(__file__).resolve().parent
EX=HERE/"examples/fixed-byte-parquet"


class FixedByteParquetTests(unittest.TestCase):
    def test_native_capture(self):
        for tag in ("2501","2700"):
            x=json.loads((HERE/f"fixed-byte-parquet-{tag}-observed.json").read_bytes())
            self.assertEqual(len(x["rows"]),12)
            for row in x["rows"]:
                self.assertEqual(row["receipt"]["matched"],row["mode"].endswith("-fixed"))
                if row["mode"]=="numpy-infer":self.assertEqual(row["r1_observed_hex"],"42")
                elif row["mode"]=="list-infer":self.assertEqual(row["r1_observed_hex"],"420043")
                else:self.assertTrue(row["r1_observed_hex"].startswith("42004300"))

    @unittest.skipUnless(importlib.util.find_spec("pyarrow"),"optional pyarrow")
    def test_actual_files(self):
        raw=(EX/"plan.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"228afb2a835850647cc6a434ac3c31bbcd5368a2b0fca3613c714db1cf823a65")
        plan=json.loads(raw)
        self.assertTrue(inspect(plan,EX/"fixed.parquet")["matched"])
        wrong=inspect(plan,EX/"inferred.parquet")
        self.assertFalse(wrong["matched"])
        self.assertFalse(wrong["width_matches"])
        self.assertIn("r1",wrong["wrong"])
