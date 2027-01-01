import importlib.util
import tempfile
import unittest
from pathlib import Path
from parquet_literal_projection import literal_ordinals, iter_literal_batches

class LiteralOrdinals(unittest.TestCase):
    def test_literal_and_order(self):
        self.assertEqual(literal_ordinals(["a","a.b","é","e\u0301"],["a.b","e\u0301","a"]),[1,3,0])
    def test_invalid(self):
        for schema,req in [(["a","a"],["a"]),(["a"],[]),(["a"],["a","a"]),(["a"],["a.b"]),(["a"],"a"),("a",["a"]),(None,["a"]),(["a"],[1])]:
            with self.subTest(schema=schema,req=req),self.assertRaises(ValueError):
                literal_ordinals(schema,req)

@unittest.skipUnless(importlib.util.find_spec("pyarrow"),"optional PyArrow native trial")
class NativeLiteralProjection(unittest.TestCase):
    def test_native_batches(self):
        import pyarrow as pa
        import pyarrow.parquet as pq
        from parquet_literal_replay import layouts
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"sample.parquet"
            for name,source in layouts().items():
                pq.write_table(source,path,row_group_size=2)
                f=pq.ParquetFile(path)
                try:
                    names=source.schema.names
                    for req in [[i] for i in names]+[list(reversed(names)),names[::2]]:
                        for groups,target in [(None,source),([1],source.slice(2,2)),([1,0],pa.concat_tables([source.slice(2,2),source.slice(0,2)]))]:
                            # independent roster from original source, not decoded output
                            expected=target.select([names.index(x) for x in req])
                            batches=list(iter_literal_batches(f,req,batch_size=1,row_groups=groups))
                            got=pa.Table.from_batches(batches)
                            with self.subTest(layout=name,req=req,groups=groups):
                                self.assertEqual(got.schema.names,req)
                                self.assertTrue(got.equals(expected))
                                self.assertTrue(all(b.num_rows<=1 for b in batches))
                    for groups in ([0,0],[2],[-1],[True],"0"):
                        with self.assertRaises(ValueError):
                            list(iter_literal_batches(f,[names[0]],row_groups=groups))
                finally:f.close()
