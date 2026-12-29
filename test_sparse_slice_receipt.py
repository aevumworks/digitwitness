import itertools
import unittest
from sparse_slice_receipt import project

class SparseSliceTest(unittest.TestCase):
    def test_all_small(self):
        for n in range(8):
            for mask in range(1<<n):
                p=[i for i in range(n) if mask&(1<<i)]
                for start,stop,step in itertools.product((None,-9,-1,0,3,9),(None,-9,-1,0,3,9),(-3,-1,1,3)):
                    s=slice(start,stop,step)
                    dense=list(range(n))[s]
                    self.assertEqual(project(n,p,s),(len(dense),[(i,p.index(v)) for i,v in enumerate(dense) if v in p]))
    def test_very_large(self):
        self.assertEqual(project(2**31-1,[0,100,2**31-2],slice(None,None,-1)),(2**31-1,[(0,2),(2**31-102,1),(2**31-2,0)]))
    def test_reject(self):
        for n,p,s in [(3,[1,1],slice(None)),(3,[3],slice(None)),(3,[True],slice(None)),(3,[2,1],slice(None)),(3,[1],slice(None,None,0)),(2**31,[],slice(None)),(3,[1],slice(True)),(3,iter([1]),slice(None))]:
            with self.assertRaises(ValueError):
                project(n,p,s)
