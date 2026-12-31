import math,unittest
from arrow_float_narrowing_receipt import review,rounded

class NarrowingReceipt(unittest.TestCase):
    def test_boundaries(self):
        a=[16777217.,-16777217.,1.1,2.**-150,-2.**-150,2.**-149,3.4028236e38,-0.,float("inf"),float("nan"),None]
        b=[rounded(x) for x in a]
        self.assertEqual(review(a,b)["precision_loss_rows"],[0,1,2,3,4,6])
        self.assertFalse(review(a,b)["matched"])
        self.assertTrue(review(a,b,True)["matched"])
        self.assertEqual(math.copysign(1,b[4]),-1)
    def test_wrong_rounding_and_count(self):
        a=[0.,-0.,None,float("nan"),16777217.]
        b=[-0.,0.,0.,float("inf"),16777218.]
        self.assertEqual(review(a,b,True)["wrong_binary32_rows"],list(range(5)))
        self.assertFalse(review(a,b[:-1],True)["count_matches"])
        self.assertFalse(review(a,a+[0.],True)["matched"])
    def test_type(self):
        with self.assertRaises(ValueError):review([1],[1.])
        with self.assertRaises(ValueError):review([True],[1.])
