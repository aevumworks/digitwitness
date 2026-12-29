import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest

from examples.parquet_int64_stats_replay import make, changed_footer, VALUES, run
from parquet_int64_stats_receipt import review


class NativeStatsTests(unittest.TestCase):
    def inspect(self,raw,column="value"):
        return review(raw,column,hashlib.sha256(raw).hexdigest())

    def test_real_footer_only_pruning_loss(self):
        rows=run()
        self.assertEqual(rows["wrong"]["filtered_count"],2)
        self.assertEqual(rows["wrong"]["expected_count"],4)
        self.assertEqual(rows["wrong"]["failed_groups"],[1])
        self.assertTrue(rows["wider"]["receipt_matches"])

    def test_missing_stats_not_a_clean_receipt_and_null_control(self):
        no_stats=self.inspect(make(write_statistics=False))
        self.assertFalse(no_stats["matched"])
        self.assertTrue(no_stats["unavailable"])
        self.assertFalse(no_stats["has_mismatch"])
        nulls=self.inspect(make([None,None,1,None]))
        self.assertTrue(nulls["matched"])
        self.assertEqual(nulls["row_groups"][0]["bounds"],"not_applicable")

    def test_cli_rejects_wrong_pin_and_returns_scoped_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"fixture.parquet"
            def run_cli(raw,pin=None):
                p.write_bytes(raw)
                result=subprocess.run([sys.executable,"-B","-m","parquet_int64_stats_receipt",str(p),"--column","value","--require-sha256",pin or hashlib.sha256(raw).hexdigest()],capture_output=True)
                return result.returncode
            self.assertEqual(run_cli(make()),0)
            self.assertEqual(run_cli(make(write_statistics=False)),2)
            self.assertEqual(run_cli(changed_footer(make(),[(VALUES[2],1000000000031),(VALUES[3],1000000000043)])),1)
            self.assertEqual(run_cli(make(),"0"*64),2)
