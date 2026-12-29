import itertools,operator,unittest
from inequality_partition_receipt import expected,review
class Inequality(unittest.TestCase):
    def test_exact_null_and_bag(self):
        left=[{'id':str(i),'value':v} for i,v in enumerate((None,-2**63,0,0,2**63-1))]
        for sign,op in [('<',operator.lt),('<=',operator.le),('>',operator.gt),('>=',operator.ge)]:
            for n in range(4):
                for rs in itertools.product((None,-2**63,0,2**63-1),repeat=n):
                    p={'left':left,'right':list(rs),'op':sign};yes=[r['id'] for r in left if any(r['value'] is not None and v is not None and op(r['value'],v) for v in rs)];no=[r['id'] for r in left if r['id'] not in yes]
                    self.assertEqual(expected(p),{'semi':yes,'anti':no});self.assertTrue(review(p,{'semi':yes[::-1],'anti':no[::-1]})['matched']);self.assertFalse(review(p,{'semi':yes+no[:1],'anti':no[1:]})['matched'])
    def test_reject_coercion(self):
        with self.assertRaises(ValueError):expected({'left':[{'id':'x','value':True}],'right':[1],'op':'<'})
        with self.assertRaises(ValueError):expected({'left':[],'right':[1.0],'op':'<'})
