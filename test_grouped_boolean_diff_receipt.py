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
