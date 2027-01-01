import unittest
from ecdf_finite_receipt import review
class ECDF(unittest.TestCase):
    def test_nulls(self):
        s=[3,None,1,2,None]
        r=review(s,[1,2,3,None,None],[.2,.4,.6,.8,1],"probability")
        self.assertFalse(r["matches"]);self.assertEqual(r["wrong_levels"],3)
    def test_ties(self):
        self.assertTrue(review([1,1,3,None],[1,1,3],[.333333333333,.666666666667,1],"probability")["matches"])
        self.assertTrue(review([1,1,3,None],[1,3],[2,3],"count")["matches"])
    def test_count_missing(self):
        r=review([1,None,2],[1,2,None],[1,2,3],"count")
        self.assertTrue(r["finite_levels_match"]);self.assertFalse(r["matches"])
    def test_wrong(self):
        self.assertFalse(review([1,2],[1,2],[1,1],"probability")["matches"])
        with self.assertRaises(ValueError):review([None],[],[],"count")
if __name__=="__main__":unittest.main()
