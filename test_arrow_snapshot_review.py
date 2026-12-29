import unittest
from try_arrow_snapshot_ownership import run
class ReviewTest(unittest.TestCase):
    def test_native_capture(self):
        r=run()
        self.assertEqual((r["checks"],r["matches"],r["mismatches"],r["unavailable"]),(18,7,7,4))
