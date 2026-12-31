import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from parquet_nested_filter_file_review import compare_ids, load_plan
from parquet_nested_filter_replay import ROWS


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class PlanTests(unittest.TestCase):
    def test_order_and_duplicates(self):
        self.assertTrue(compare_ids([1,2],[1,2])["matched"])
        self.assertFalse(compare_ids([1,2],[2,1])["matched"])
        d=compare_ids([1,2],[1,1])
        self.assertEqual((d["missing_ids"],d["duplicate_observed_count"]),([2],1))

    def test_approved_shape(self):
        p={"source_sha256":"0"*64,"id_column":"rid","clauses":[{"field":["record","id"],"op":"==","value":1}],"expected_ids":[0,4]}
        raw=json.dumps(p).encode()
        self.assertEqual(load_plan(raw,sha(raw))[1],[(("record","id"),"==",1)])
        for bad in ({**p,"expected_ids":[0,0]},{**p,"clauses":[{"field":["record"],"op":"==","value":1}]},
                    {**p,"clauses":[{"field":"rid","op":"==","value":True}]}):
            b=json.dumps(bad).encode()
            with self.assertRaises(ValueError):load_plan(b,sha(b))
        with self.assertRaises(ValueError):load_plan(raw,"0"*64)


@unittest.skipUnless(importlib.util.find_spec("pyarrow"),"optional native PyArrow")
class NativeFileTests(unittest.TestCase):
    def test_real_files(self):
        import pyarrow as pa
        import pyarrow.parquet as pq
        schema=pa.schema([("rid",pa.int64()),("record",pa.struct([("id",pa.int64())])),
                          ("record.id",pa.int64()),("group",pa.string())])
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/"源 数据.parquet"
            plan=Path(tmp)/"批准 计划.json"
            pq.write_table(pa.Table.from_pylist(ROWS,schema=schema),source,row_group_size=3)
            raw=source.read_bytes()
            for field,v,expected,want in ((["record","id"],1,[0,4],0),("record.id",1,[1,3,5],0),
                                         (["record","id"],1,[4,0],1),(["record","id"],1,[1,2],1),
                                         (["record","unknown"],1,[],2),(["record","id"],99,[],0)):
                data={"source_sha256":sha(raw),"id_column":"rid","clauses":[{"field":field,"op":"==","value":v}],"expected_ids":expected}
                body=json.dumps(data).encode()
                plan.write_bytes(body)
                command=[sys.executable,"-B","parquet_nested_filter_file_review.py",str(source),str(plan),"--require-approved-sha256",sha(body)]
                result=subprocess.run(command,capture_output=True,timeout=15)
                self.assertEqual(result.returncode,want,result.stderr.decode())
                if want<2:self.assertEqual(json.loads(result.stdout)["matched"],want==0)
                self.assertEqual(source.read_bytes(),raw)
                self.assertEqual(plan.read_bytes(),body)
            command[-1]="0"*64
            self.assertEqual(subprocess.run(command,capture_output=True,timeout=15).returncode,2)


if __name__=="__main__":
    unittest.main()
