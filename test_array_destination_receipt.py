import importlib.util
import unittest
from array_destination_receipt import record,review
@unittest.skipUnless(importlib.util.find_spec("numpy"),"requires NumPy")
class DestinationTests(unittest.TestCase):
    def test_distinct_equal_destinations_and_missing_write(self):
        import numpy as np
        expected=np.arange(4,dtype=np.int64)
        a,b=expected.copy(),expected.copy()
        plan=[{"id":i,**record(expected)} for i in ("a","b")]
        self.assertTrue(review(plan,[("a",a),("b",b)])["match"])
        self.assertEqual(review(plan,[("a",a),("b",a)])["reused_objects"],["b"])
        b.fill(0)
        self.assertEqual(review(plan,[("a",a),("b",b)])["changed_ids"],["b"])
        self.assertEqual(review(plan,[("a",a)])["missing_ids"],["b"])
        self.assertTrue(review(plan,[("b",expected.copy()),("a",a)])["order_changed"])
        self.assertTrue(np.array_equal(a,expected))
    def test_dtype_and_shape_separate(self):
        import numpy as np
        a=np.arange(4,dtype=np.int64);p=[{"id":"a",**record(a)}]
        for b in (a.astype(np.float64),a.reshape(2,2)):
            self.assertFalse(review(p,[("a",b)])["match"])
