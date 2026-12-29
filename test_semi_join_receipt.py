import unittest
from semi_join_receipt import expected,review
class SemiJoinTests(unittest.TestCase):
    def test_unknown_and_multiplicity(self):
        for truth in ([],[False,None],[None,None]):
            p={"left_ids":["1","2"],"right_truth":truth}
            self.assertEqual(expected(p),[])
        p={"left_ids":["1","2"],"right_truth":[False,True,None,True]}
        self.assertTrue(review(p,["2","1"])["matched"])
        self.assertEqual(review(p,["1","1","2","2"])["extra_occurrences"],2)
        self.assertEqual(review(p,[])["missing_occurrences"],2)
        self.assertEqual(review(p,["1","3"])["unknown_rows"],1)
    def test_strict_plan(self):
        p={"left_ids":["1"],"right_truth":[1]}
        with self.assertRaises(ValueError):expected(p)
        with self.assertRaises(ValueError):expected({"left_ids":["1","1"],"right_truth":[True]})
