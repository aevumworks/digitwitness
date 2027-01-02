import unittest
import pyarrow as pa
from arrow_exact_chunks import partition,review

class ArrowExactChunksTests(unittest.TestCase):
    def test_schema_and_padding(self):
        schema=pa.schema([pa.field("id",pa.int64(),False),pa.field("text",pa.string())],metadata={b"source":b"fixture"})
        t=pa.Table.from_arrays([pa.array([1,2,3,4]),pa.array(["a",None,"b","c"])],schema=schema)
        parts=partition(t,6)
        self.assertEqual([p.num_rows for p in parts],[1,1,1,1,0,0])
        self.assertTrue(review(t,parts,6)["matched"])
        self.assertFalse(review(t,parts[:-1],6)["matched"])
        wrong=parts.copy();wrong[0],wrong[1]=wrong[1],wrong[0]
        self.assertFalse(review(t,wrong,6)["matched"])
        wrong=parts.copy();wrong[-1]=wrong[-1].replace_schema_metadata({})
        self.assertFalse(review(t,wrong,6)["schema_matches"])

    def test_empty(self):
        t=pa.table({"id":pa.array([],type=pa.int32())})
        self.assertTrue(review(t,partition(t,3),3)["matched"])
        b=pa.record_batch([pa.array([],type=pa.int32())],names=["id"])
        self.assertTrue(review(b,partition(b,3),3)["matched"])
        for n in (0,True,4097):
            with self.assertRaises(ValueError):partition(t,n)
