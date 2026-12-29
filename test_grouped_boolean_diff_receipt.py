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
