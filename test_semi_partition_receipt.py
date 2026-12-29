import unittest
from semi_partition_receipt import review
class PartitionTests(unittest.TestCase):
    def test_disjoint_complete_bag(self):
        p={"left_ids":["1","2","3"]}
        self.assertTrue(review(p,{"semi":["2"],"anti":["3","1"]})["matched"])
        r=review(p,{"semi":["2","2"],"anti":["3","2"]});self.assertFalse(r["matched"])
        self.assertEqual((r["missing_occurrences"],r["extra_occurrences"],r["overlap_ids"]),(1,2,1))
        self.assertFalse(review(p,{"semi":["1"],"anti":["3","x"]})["matched"])
        # Invariant cannot distinguish an entire swapped partition.
        r=review(p,{"semi":["3","1"],"anti":["2"]});self.assertTrue(r["matched"]);self.assertFalse(r["predicate_semantics_verified"])
        with self.assertRaises(ValueError):review({"left_ids":["1","1"]},{"semi":["1"],"anti":["1"]})
