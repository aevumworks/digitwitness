import unittest
from grouped_boolean_diff_receipt import reference,review
class TestBooleanDiff(unittest.TestCase):
    def test_source_order_group_and_null(self):
        rows=[{"id":str(i),"group":g,"value":v} for i,(g,v) in enumerate(zip("ababa",[True,False,False,True,None]))]
        self.assertEqual(reference(rows,1),{"0":None,"2":True,"4":None,"1":None,"3":True})
        self.assertEqual(reference(rows,-1),{"0":True,"2":None,"4":None,"1":True,"3":None})
        x=reference(rows,0);self.assertEqual(x,{"0":False,"2":False,"4":None,"1":False,"3":False})
        self.assertFalse(review(rows,0,x|{"0":0})["matched"])
        self.assertTrue(review(rows,0,x)["matched"])
        with self.assertRaises(ValueError):review(rows,0,{"0":False})
        with self.assertRaises(ValueError):reference(rows+rows,1)

    def test_pinned_capture_numeric_is_not_boolean(self):
        import hashlib,json
        from grouped_boolean_diff_receipt import verify_bytes
        rows=[{"id":"a","group":"g","value":True},{"id":"b","group":"g","value":False}]
        plan=json.dumps({"rows":rows,"periods":1}).encode()
        pin=hashlib.sha256(plan).hexdigest()
        def capture(values):return json.dumps({"plan_sha256":pin,"values":values}).encode()
        self.assertTrue(verify_bytes(plan,capture({"a":None,"b":True}),pin)["matched"])
        self.assertFalse(verify_bytes(plan,capture({"a":None,"b":-1}),pin)["matched"])
        self.assertFalse(verify_bytes(plan,capture({"a":None,"b":1}),pin)["matched"])
        for v in ({"a":None},{"a":None,"b":"true"},{"a":None,"b":float("nan")}):
            with self.assertRaises(ValueError):verify_bytes(plan,capture(v),pin)
        with self.assertRaises(ValueError):verify_bytes(plan,capture(None),pin)
        with self.assertRaises(ValueError):verify_bytes(plan,capture({"a":None,"b":True}),"0"*64)


    def test_streamed_review_order_roster_and_every_lag(self):
        import random
        rng=random.Random(41)
        for n in (1,2,17,100):
            rows=[{"id":str(i),"group":rng.choice("abc"),"value":rng.choice((None,True,False))}
                  for i in range(n)]
            for lag in (-101,-3,-1,0,1,3,101):
                expected={}
                for group in dict.fromkeys(r["group"] for r in rows):
                    subset=[r for r in rows if r["group"]==group]
                    for i,r in enumerate(subset):
                        j=i-lag
                        a=r["value"]
                        b=subset[j]["value"] if 0<=j<len(subset) else None
                        expected[r["id"]]=None if a is None or b is None else a!=b
                self.assertEqual(list(reference(rows,lag).items()),list(expected.items()))
                observed=dict(reversed(list(expected.items())))
                self.assertTrue(review(rows,lag,observed)["matched"])
                for ident in list(expected)[::2]:
                    observed[ident]=0 if expected[ident] is not None else False
                different=[k for k,v in expected.items()
                           if type(observed[k]) is not type(v) or observed[k]!=v]
                self.assertEqual(review(rows,lag,observed)["different_ids"],different)
                bad=dict(observed);bad.pop(rows[-1]["id"]);bad["extra"]=None
                with self.assertRaises(ValueError):review(rows,lag,bad)
                with self.assertRaises(ValueError):review(rows,lag,observed|{"extra":None})
                with self.assertRaises(ValueError):review(rows+[rows[-1]],lag,observed)
