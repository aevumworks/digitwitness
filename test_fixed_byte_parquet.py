import hashlib
import json
from pathlib import Path
import unittest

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

    def test_pinned_file_evidence(self):
        self.assertEqual(hashlib.sha256((EX/'plan.json').read_bytes()).hexdigest(),'228afb2a835850647cc6a434ac3c31bbcd5368a2b0fca3613c714db1cf823a65')
        self.assertEqual(hashlib.sha256((EX/'fixed.parquet').read_bytes()).hexdigest(),'84a36abf1ae8895de279f3e938589c4886ff773b606bd994e50e25ce82adc3ca')
        self.assertEqual(hashlib.sha256((EX/'inferred.parquet').read_bytes()).hexdigest(),'06d524781e84aaec183baf3eff7d0959adfc0dc329737bb78f19ec214d619d8e')
