import unittest
from chunk_search_window import approved_window_search
import pyarrow as pa
from pyarrow import compute as pc

class WindowNativeTests(unittest.TestCase):
    def test_source_mismatch_and_rechunked_view(self):
        p={"chunks":[[2,4,None],[None,None]],"needles":[4,8,None],"side":"right","null_placement":"end"}
        for a in (pa.chunked_array([[2,4,None],[None,None]],type=pa.int64()),
                  pa.chunked_array([[2],[4,None,None,None]],type=pa.int64())):
            trimmed,got=approved_window_search(a,p)
            self.assertEqual(got,[2,2,None])
            self.assertEqual(trimmed.to_pylist(),[2,4])
        with self.assertRaises(ValueError):
            approved_window_search(pa.chunked_array([[2,5,None],[None,None]],type=pa.int64()),p)
    def test_run_end_leading_null(self):
        p={"chunks":[[None],[None,2],[4]],"needles":[1,2,4,8,None],"side":"left","null_placement":"start"}
        a=pa.chunked_array([pc.run_end_encode(pa.array(c,type=pa.int64())) for c in p["chunks"]])
        trimmed,got=approved_window_search(a,p)
        self.assertEqual(trimmed.to_pylist(),[2,4])
        self.assertEqual(got,[2,2,3,4,None])

    def test_large_block_boundary_mismatch_and_partition_independence(self):
        from chunk_search_window import VALIDATION_BLOCK
        n=VALIDATION_BLOCK*2+3
        for place in ("start","end"):
            base=list(range(n-2))
            values=[None,None]+base if place=="start" else base+[None,None]
            plan={"chunks":[values[:13],[],values[13:]],"needles":[-1,0,n,None],
                  "side":"right","null_placement":place}
            for run_end in (False,True):
                def native(seq):
                    parts=[pa.array(seq[i:i+137],type=pa.int64()) for i in range(0,len(seq),137)]
                    return pa.chunked_array([pc.run_end_encode(x) for x in parts] if run_end else parts)
                original=native(values)
                trimmed,got=approved_window_search(original,plan)
                self.assertEqual(trimmed.to_pylist(),base)
                self.assertEqual(got,[2,3,n,None] if place=="start" else [0,1,n-2,None])
                for pos in (VALIDATION_BLOCK-1,VALIDATION_BLOCK,n-3):
                    changed=values.copy();changed[pos]=changed[pos]+1
                    with self.assertRaises(ValueError):
                        approved_window_search(native(changed),plan)
