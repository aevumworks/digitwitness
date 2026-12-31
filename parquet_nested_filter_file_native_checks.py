"""Native file integration checks; explicitly selected by pinned CI."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from parquet_nested_filter_replay import ROWS


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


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
