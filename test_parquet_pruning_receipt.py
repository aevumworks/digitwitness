import hashlib,json,unittest
from pathlib import Path
from parquet_pruning_receipt import count_read
class TestPruning(unittest.TestCase):
    def test_actual_patterns(self):
        push="[ParquetFileReader]: Predicate pushdown: reading 1 / 5 row groups"
        defer="[ParquetFileReader]: Deferred cached reads: 1 / 1 row groups"
        self.assertEqual(count_read(push+"\n"+defer,5)["read"],1)
        self.assertEqual(count_read("[ParquetFileReader]: Deferred cached reads: 5 / 5 row groups",5)["read"],5)
        self.assertEqual(count_read(push,4)["status"],"unavailable")
        self.assertEqual(count_read(push+"\n"+push,5)["status"],"unavailable")
        self.assertEqual(count_read(push+"\n"+defer.replace("1 / 1","2 / 2"),5)["status"],"unavailable")
        self.assertEqual(count_read("logical plan: SELECTION",5)["status"],"unavailable")
    def test_pinned_native(self):
        for name,digest in [("polars-having-1442-observed.json","167becffdcb9cf30c550cc759694a1f2b30ce3241c302f0bac192ca1864fad43"),("polars-having-220-observed.json","98c885d322ae7400bea4828a38326bfc736e6687b0d57e85614fc4f4cd3c06f8")]:
            raw=Path(__file__).with_name(name).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),digest)
            rows=json.loads(raw);self.assertEqual(len(rows),24)
            self.assertEqual(sum(x["matches"] for x in rows if x["style"]=="where"),12)
            if "220" in name:
                self.assertTrue(all(x["matches"] for x in rows))
                self.assertEqual(sum(x["pruning"]["read"] for x in rows if x["style"]=="having"),60)
                self.assertEqual(sum(x["pruning"]["read"] for x in rows if x["style"]=="where"),36)
            else:self.assertEqual(sum(x["matches"] for x in rows if x["style"]=="having"),0)
