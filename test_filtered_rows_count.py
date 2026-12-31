import itertools
import unittest
from filtered_rows_count import counts


class FilteredRowsTest(unittest.TestCase):
    def test_exhaustive_small_frames(self):
        opts=[(None,None),(None,True),(0,False),(0,True),(0,None)]
        for config in itertools.product(opts,repeat=3):
            rows=[(i,0,0,v,f) for i,(v,f) in enumerate(config)][::-1]
            for lo,hi in itertools.product([None,-3,-1,0,1,3],repeat=2):
                if lo is not None and hi is not None and lo>hi:continue
                want=[]
                for row in rows:
                    i=row[0]
                    n=sum((lo is None or j-i>=lo) and (hi is None or j-i<=hi)
                          and v is not None and f is True for j,(v,f) in enumerate(config))
                    want.append((i,n))
                self.assertEqual(counts(rows,lo,hi),want)

    def test_partitions_and_order(self):
        rows=[(9,1,1,0,True),(3,2,0,1,True),(1,1,0,0,True),(2,1,0,None,True)]
        self.assertEqual(counts(rows,None,0),[(9,2),(3,1),(1,1),(2,1)])

    def test_invalid(self):
        for rows in [[(0,0,0,1,1)],[(0,0,0,1,True),(0,1,0,1,True)]]:
            with self.assertRaises(ValueError):
                counts(rows,None,0)
