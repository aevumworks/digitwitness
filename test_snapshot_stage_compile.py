import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from snapshot_stage_compile import read_plan,collect_verified,main

class TestCompile(unittest.TestCase):
    def test_plan_pin_duplicate_and_shape(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"plan"
            for raw in (b'{"rows":[],"rows":[],"stages":[]}',b'{"rows":[]}',b'[]'):
                p.write_bytes(raw)
                with self.assertRaises(ValueError):
                    read_plan(p,hashlib.sha256(raw).hexdigest())
            raw=b'{"rows":[{"x":1}],"stages":[{"x":["column","x"]}]}'
            p.write_bytes(raw)
            self.assertEqual(read_plan(p,hashlib.sha256(raw).hexdigest()),json.loads(raw))
            with self.assertRaises(ValueError):
                read_plan(p,"0"*64)

    def test_verified_refuses_wrong_native_values(self):
        with patch("snapshot_stage_compile.compile_query") as fake:
            fake.return_value.collect.return_value.to_dicts.return_value=[{"x":2}]
            with self.assertRaises(ValueError):
                collect_verified([{"x":1}],[{"x":["column","x"]}])

    def test_no_output_on_wrong_result(self):
        with tempfile.TemporaryDirectory() as d:
            plan=Path(d)/"plan";output=Path(d)/"out"
            raw=b'{"rows":[{"x":1}],"stages":[{"x":["column","x"]}]}'
            plan.write_bytes(raw)
            cmd=[str(plan),str(output),"--plan-sha256",hashlib.sha256(raw).hexdigest()]
            with patch("snapshot_stage_compile.collect_verified",side_effect=ValueError("wrong result")):
                self.assertEqual(main(cmd),2)
            self.assertFalse(output.exists())
            with patch("snapshot_stage_compile.collect_verified",return_value=[{"x":1}]):
                self.assertEqual(main(cmd),0)
                before=output.read_bytes()
                self.assertEqual(main(cmd),2)
                self.assertEqual(output.read_bytes(),before)

if __name__=="__main__":
    unittest.main()
