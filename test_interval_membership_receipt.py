import unittest
from interval_membership_receipt import expected,review,DAY_US
class IntervalMembershipTests(unittest.TestCase):
    def test_comparison_not_storage(self):
        for kind in ("interval","list","union","map","struct"):
            key="k" if kind in ("union","map","struct") else None
            p={"kind":kind,"left":[{"interval":[1,0,0],"key":key}],"right":[{"interval":[0,29,DAY_US],"key":key}]}
            self.assertTrue(review(p,{"has_any":True,"has_all":True})["matched"])
            self.assertFalse(review(p,{"has_any":False,"has_all":False})["matched"])
            self.assertEqual(expected(dict(p,right=[])),{"has_any":False,"has_all":True})
    def test_key_and_nonnull(self):
        p={"kind":"map","left":[{"interval":[0,1,0],"key":"x"}],"right":[{"interval":[0,0,DAY_US],"key":"y"}]}
        self.assertEqual(expected(p),{"has_any":False,"has_all":False})
        with self.assertRaises(ValueError):expected(dict(p,left=[None]))
