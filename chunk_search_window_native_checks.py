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
