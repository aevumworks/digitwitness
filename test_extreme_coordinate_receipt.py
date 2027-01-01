import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from extreme_coordinate_receipt import expected, matches

HERE=Path(__file__).resolve().parent
DEMO=HERE/"examples/extreme-coordinate"


class ExtremeCoordinateTests(unittest.TestCase):
    def test_missing_and_infinity(self):
        case={"mode":"min","dimensions":[{"name":"y","labels":[1,2]}],"values":[None,"+inf"]}
        self.assertEqual(expected(case),{"value":"+inf","coordinates":[{"dimension":"y","position":1,"label":2}]})
        case["values"]=[None,None]
        self.assertIsNone(expected(case))

    def test_tie_and_int(self):
        case={"mode":"max","dimensions":[{"name":"row","labels":["同","同"]},{"name":"col","labels":[4,3]}],
              "values":[2**63-2,2**63-1,2**63-1,0]}
        answer=expected(case)
        self.assertEqual(answer["value"],2**63-1)
        self.assertEqual([x["position"] for x in answer["coordinates"]],[0,1])

    def test_contract(self):
        case={"mode":"min","dimensions":[{"name":"x","labels":[1,2]}],"values":[True,3]}
        with self.assertRaises(ValueError):
            expected(case)
        case["values"]=[1]
        with self.assertRaises(ValueError):
            expected(case)
        self.assertFalse(matches({"position":0},{"position":False}))

    def test_example_cli(self):
        digest="f06ff092e5582c427da684407674265482d88459dccdfa14768307bda14642c3"
        self.assertEqual(hashlib.sha256((DEMO/"plan.json").read_bytes()).hexdigest(),digest)
        for name,code in (("delivered",0),("wrong-position",1)):
            p=subprocess.run([sys.executable,"-S",str(HERE/"extreme_coordinate_receipt.py"),str(DEMO/"plan.json"),
                              str(DEMO/(name+".json")),"--plan-sha256",digest],capture_output=True,text=True)
            self.assertEqual(p.returncode,code,p.stderr)
            rows=json.loads(p.stdout)
            self.assertEqual(sum(not x["accepted"] for x in rows.values()),0 if code==0 else 3)
