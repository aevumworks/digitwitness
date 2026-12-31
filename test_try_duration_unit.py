import unittest
from try_duration_unit import run

class DurationTrial(unittest.TestCase):
    def test_pinned_native_receivers(self):
        d=run()
        self.assertTrue(d["inputs_unchanged"])
        self.assertEqual(d["native_serializations_this_run"],0)
        self.assertEqual([r["exit"] for r in d["cases"]],[0,0,0,0,0,0,1,1,1,1,2,2]*2)
        self.assertEqual([len(r["different"]) for r in d["cases"] if r["case"].startswith("milliseconds-subclass")],[11]*4)
