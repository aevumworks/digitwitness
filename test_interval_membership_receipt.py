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
    def test_smaller_index_matches_independent_rosters(self):
        from itertools import product
        for kind in ("interval","list","union","map","struct"):
            def element(v):
                return {"interval":[v//30,v%30,0],
                        "key":"k" if kind in ("union","map","struct") else None}
            def truth(a,b):
                return {"has_any":any(x==y for x in a for y in b),
                        "has_all":all(any(x==y for x in a) for y in b)}
            rosters=[vs for n in range(4) for vs in product((0,30,31),repeat=n)]
            for left,right in product(rosters,repeat=2):
                plan={"kind":kind,"left":[element(v) for v in left],
                      "right":[element(v) for v in right]}
                self.assertEqual(expected(plan),truth(left,right))
            large=[element(i) for i in range(10000)]
            small=[element(0),element(30),element(30)]
            for a,b,out in ((large,small,{"has_any":True,"has_all":True}),
                            (small,large,{"has_any":True,"has_all":False})):
                self.assertEqual(expected({"kind":kind,"left":a,"right":b}),out)
            for a,b in ((large+[None],small),(small,large+[None]),([],large+[None]),(large+[None],[])):
                with self.assertRaises(ValueError):
                    expected({"kind":kind,"left":a,"right":b})
