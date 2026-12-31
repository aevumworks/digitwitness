import itertools
import unittest
from filtered_range_count import prefix_counts


class RangePeerTests(unittest.TestCase):
    def test_exhaustive_small_peers(self):
        opts=[(k,v,f) for k in (None,-1,0) for v,f in [(None,True),(0,False),(0,True),(0,None)]]
        for config in itertools.product(opts,repeat=3):
            rows=[(i,0,k,v,f) for i,(k,v,f) in enumerate(config)][::-1]
            for desc,nf in itertools.product((False,True),repeat=2):
                def included(a,b):
                    if a is None:return b is None or nf
                    if b is None:return not nf
                    return a>=b if desc else a<=b
                want=[(i,sum(included(kj,ki) and vj is not None and fj is True for kj,vj,fj in config))
                      for i,_,ki,_,_ in rows]
                self.assertEqual(prefix_counts(rows,descending=desc,nulls_first=nf),want)

    def test_partitions_duplicate_and_null(self):
        r=[(1,0,None,1,True),(2,1,None,2,True),(3,0,None,None,True)]
        self.assertEqual(prefix_counts(r),[(1,1),(2,1),(3,1)])
        with self.assertRaises(ValueError):prefix_counts(r+r)
