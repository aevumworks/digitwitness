import unittest
from try_numpy_comparison_order import run
class ReviewTest(unittest.TestCase):
    def test_native_capture(self):
        result=run()
        self.assertEqual((result["checks"],result["matches"],result["mismatches"],result["unavailable"]),(19,6,7,6))
