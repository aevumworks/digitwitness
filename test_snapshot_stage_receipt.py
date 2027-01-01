import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from snapshot_stage_receipt import evaluate,receipt
class SnapshotTest(unittest.TestCase):
    def test_row_snapshot_and_null(self):
        rows=[{"old":1,"other":9},{"old":None,"other":2}]
        stages=[{"total":["literal",0]},{"old":["offset","old",3],"other":["column","old"],"total":["add","total","other"]}]
        expected=[{"old":4,"other":1,"total":9},{"old":None,"other":None,"total":2}]
        self.assertEqual(evaluate(rows,stages),expected)
        for stage in [stages[1],dict(reversed(list(stages[1].items())))]:
            self.assertEqual(evaluate(rows,[stages[0],stage]),expected)
        self.assertFalse(receipt(rows,stages,[{"old":4,"other":4,"total":9},expected[1]])["matched"])
        self.assertEqual(rows,[{"old":1,"other":9},{"old":None,"other":2}])
    def test_unknown_and_overflow(self):
        with self.assertRaises(ValueError):evaluate([{"x":1}],[{"a":["literal",0],"b":["column","a"]}])
        with self.assertRaises(ValueError):evaluate([{"x":10**12}],[{"x":["offset","x",1]}])
        with self.assertRaises(ValueError):evaluate([{"x":True}],[{"x":["literal",0]}])
    def test_cli_status(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"plan.json";q=Path(d)/"output.json"
            p.write_text(json.dumps({"rows":[{"x":1}],"stages":[{"x":["offset","x",1],"old":["column","x"]}]}))
            before=p.read_bytes()
            for data,status in (([{"x":2,"old":1}],0),([{"x":2,"old":2}],1),("{",2)):
                q.write_text(data if isinstance(data,str) else json.dumps(data))
                raw=q.read_bytes()
                r=subprocess.run([sys.executable,"-S","-B","snapshot_stage_receipt.py",str(p),str(q)],capture_output=True,timeout=10)
                self.assertEqual(r.returncode,status,r.stderr);self.assertEqual(q.read_bytes(),raw)
            self.assertEqual(p.read_bytes(),before)
