import unittest
from arrow_exact_chunks import chunk_sizes

class ExactChunkSizes(unittest.TestCase):
    def test_balanced_partition(self):
        for rows in range(100):
            for n in range(1,40):
                s=chunk_sizes(rows,n)
                self.assertEqual(len(s),n)
                self.assertEqual(sum(s),rows)
                self.assertLessEqual(max(s)-min(s),1)
                self.assertEqual(sorted(s,reverse=True),s)
        self.assertEqual(chunk_sizes(4,6),[1,1,1,1,0,0])
    def test_invalid(self):
        for rows,n in ((-1,1),(1,0),(True,1),(1,True),(1,4097)):
            with self.assertRaises(ValueError):chunk_sizes(rows,n)
