import itertools,unittest
from null_count_interval_receipt import bounds,review
class TestBounds(unittest.TestCase):
    def test_exhaustive(self):
        for sizes in itertools.product(range(4),repeat=3):
            for flags in itertools.product((False,True),repeat=3):
                for values in itertools.product(*(range(n+1) for n in sizes)):
                    plan=[dict(id=str(i),rows=n,null_count=v if f else None) for i,(n,f,v) in enumerate(zip(sizes,flags,values))]
                    possible=[range(p['rows']+1) if p['null_count'] is None else (p['null_count'],) for p in plan]
                    totals={sum(x) for x in itertools.product(*possible)}
                    r=bounds(plan)
                    self.assertEqual((r['lower'],r['upper']),(min(totals),max(totals)))
                    self.assertEqual(r['exact'],next(iter(totals)) if len(totals)==1 else None)
    def test_zero_not_unknown(self):
        p=[dict(id='a',rows=2,null_count=1),dict(id='b',rows=3,null_count=None)]
        r=review(p,dict(lower=1,upper=1,exact=1))
        self.assertFalse(r['matched']);self.assertTrue(r['unsupported_exact'])
        self.assertTrue(review(p,dict(lower=1,upper=4,exact=None))['matched'])
    def test_zero_rows(self):
        p=[dict(id='a',rows=0,null_count=None),dict(id='b',rows=3,null_count=0)]
        self.assertEqual(bounds(p)['exact'],0)
    def test_invalid(self):
        for bad in (-1,4,True):
            with self.assertRaises(ValueError):bounds([dict(id='a',rows=3,null_count=bad)])
        with self.assertRaises(ValueError):bounds([dict(id='a',rows=1,null_count=0)]*2)
if __name__=='__main__':unittest.main()
