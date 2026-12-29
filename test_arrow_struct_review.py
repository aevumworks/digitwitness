import unittest
from try_arrow_struct_identity import run
class ReviewTest(unittest.TestCase):
    def test_native_capture(self):
        r=run()
        self.assertEqual((r["checks"],r["matches"],r["mismatches"],r["unavailable"]),(27,14,8,5))
