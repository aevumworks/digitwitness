import unittest
from chunk_search_memory_replay import corpus,baseline
from chunk_search_receipt import expected

class ChunkSearchMemoryTests(unittest.TestCase):
    def test_exhaustive_layouts_and_invalid_inputs(self):
        self.assertEqual(corpus(),20000)

    def test_maximum_row_budget_and_integer_bounds(self):
        for placement in ("start","end"):
            values=[-2**63,0,0]+[2**63-1]*79997
            values=([None]*20000+values if placement=="start" else values+[None]*20000)
            plan={"chunks":[values[i:i+1000] for i in range(0,100000,1000)],
                  "needles":[-2**63,-1,0,1,2**63-1,None],"side":"right","null_placement":placement}
            self.assertEqual(expected(plan),baseline(plan))
            with self.assertRaises(ValueError):
                expected(dict(plan,chunks=plan["chunks"]+[[None]]))

if __name__=="__main__":unittest.main()
