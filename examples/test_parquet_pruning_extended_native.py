import unittest
from examples.parquet_pruning_extended_replay import run


class NativeExtendedPruningTests(unittest.TestCase):
    def test_unsigned_exact_64bit_pruning(self):
        r=run()["uint_wrong"]
        self.assertEqual((r["filtered_count"],r["expected_count"]),(2,4))
        self.assertEqual(r["bounds_mismatch"],[1])
        self.assertEqual(r["null_mismatch"],[])

    def test_null_count_mismatch_independent_of_bounds(self):
        r=run()["null_wrong"]
        self.assertEqual((r["filtered_count"],r["expected_count"]),(0,1))
        self.assertEqual(r["bounds_mismatch"],[])
        self.assertEqual(r["null_mismatch"],[1])
