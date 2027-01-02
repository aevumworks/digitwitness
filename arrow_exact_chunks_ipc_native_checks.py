import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import pyarrow as pa


def write(path, table):
    with path.open("wb") as f:
        with pa.ipc.new_file(f, table.schema) as writer:
            writer.write_table(table)


class ExactIPC(unittest.TestCase):
    def test_delivery(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "原始 source.arrow"
            output = root / "分片 output"
            schema = pa.schema([pa.field("id", pa.int64(), metadata={b"unit": b"id"}),
                                pa.field("name", pa.string())], metadata={b"v": b"1"})
            table = pa.Table.from_arrays([pa.array([2**60, None, 7]), pa.array(["甲", "乙", "丙"])], schema=schema)
            write(source, table)
            before = source.read_bytes()
            digest = hashlib.sha256(before).hexdigest()
            def call(mode, code, pin=digest, n=5):
                proc = subprocess.run([sys.executable, "-B", "arrow_exact_chunks_ipc.py",
                                       mode, str(source), pin, str(output), str(n)],
                                      text=True, capture_output=True)
                self.assertEqual(proc.returncode, code, proc.stderr + proc.stdout)
                return json.loads(proc.stdout) if proc.stdout else {}
            self.assertEqual(call("produce", 0)["expected_rows"], [1,1,1,0,0])
            self.assertTrue(call("accept", 0)["matched"])
            call("produce", 2)
            call("accept", 2, "0"*64)
            empty = output / "part-0004.arrow"
            empty.unlink()
            self.assertIn("partition roster", call("accept", 1)["issues"])
            write(empty, table.slice(3,0).replace_schema_metadata({b"v":b"2"}))
            self.assertIn("part-0004.arrow: shape/schema", call("accept", 1)["issues"])
            write(empty, table.slice(3,0))
            first = output / "part-0000.arrow"
            write(first, table.slice(1,1))
            self.assertIn("part-0000.arrow: ordered values", call("accept", 1)["issues"])
            write(first, table.slice(0,1))
            extra = output / "extra.arrow"
            write(extra, table.slice(3,0))
            self.assertIn("partition roster", call("accept", 1)["issues"])
            extra.unlink()
            self.assertTrue(call("accept", 0)["matched"])
            self.assertEqual(source.read_bytes(), before)

    def test_zero_rows(self):
        from arrow_exact_chunks_ipc import produce, accept
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "zero.arrow"
            write(source, pa.table({"id": pa.array([], type=pa.int64())}))
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            receipt = produce(source,digest,root/"parts",4)
            self.assertEqual(receipt["expected_rows"],[0]*4)
            self.assertTrue(accept(source,digest,root/"parts",4)["matched"])
            self.assertFalse(accept(source,digest,root/"parts",3)["matched"])


if __name__ == "__main__":
    unittest.main()
