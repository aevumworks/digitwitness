import unittest
from parquet_index_receipt import review
class IndexReceipt(unittest.TestCase):
    def test_exact_order_and_type(self):
        p={'names':['row'],'keys':[[10],[12],[14]],'columns':['value'],'index_kind':'RangeIndex'}
        self.assertTrue(review(p,dict(p,index_kind='Index'))['matches']);self.assertFalse(review(p,dict(p,index_kind='Index'))['index_kind_matches'])
        self.assertEqual(review(p,dict(p,keys=[[12],[10],[14]]))['changed_key_ordinals'],[1,2]);self.assertFalse(review(p,dict(p,keys=[['10'],['12'],['14']]))['matches'])
        self.assertFalse(review(p,dict(p,names=[None]))['matches']);self.assertFalse(review(p,dict(p,columns=['row','value']))['matches'])
    def test_refusal(self):
        p={'names':['row'],'keys':[[1]],'columns':['value'],'index_kind':'Index'}
        for b in (True,1.0,None):
            with self.assertRaises(ValueError):review(p,dict(p,keys=[[b]]))
