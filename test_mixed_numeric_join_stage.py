import hashlib
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mixed_numeric_join import pairs, review
from mixed_numeric_join_stage import integer_pairs, stage
from test_mixed_numeric_join import plan

SCRIPT=Path(__file__).with_name("mixed_numeric_join_stage.py")


class Stage(unittest.TestCase):
    def test_random_exact_pair_equivalence(self):
        rng=random.Random(212)
        for _ in range(300):
            b=rng.choice([0,2**20,2**53,2**60,-2**62])
            a=[b+rng.randrange(-16,17) for _ in range(rng.randrange(20))]
            c=[float(b+rng.randrange(-16,17)) for _ in range(rng.randrange(15))]
            c.extend([0.,-0.,float(2**63),float(-2**63),5e-324,-0.5,1.5])
            for how in ("left","inner"):
                p=plan(a,c,how)
                self.assertEqual(list(integer_pairs(p)),list(pairs(p)))

    def test_native_file_stage(self):
        with tempfile.TemporaryDirectory() as directory:
            d=Path(directory)
            p=d/"plan.json";target=d/"new.json"
            source=plan([2**53,2**53+1,0,-2**63,2**63-1],
                        [float(2**53),-0.,0.,float(-2**63),float(2**63),0.5])
            p.write_bytes(json.dumps(source).encode())
            original=p.read_bytes();pin=hashlib.sha256(original).hexdigest()
            r=stage(p,target,pin)
            self.assertTrue(r["accepted"])
            output=target.read_bytes()
            self.assertTrue(review(source,json.loads(output))["accepted"])
            with self.assertRaises(FileExistsError):
                stage(p,target,pin)
            self.assertEqual(output,target.read_bytes())
            self.assertEqual(original,p.read_bytes())
            with self.assertRaises(ValueError):
                stage(p,d/"bad.json","0"*64)
            self.assertFalse((d/"bad.json").exists())
            # Fail closed if the independent review refuses.
            with patch("mixed_numeric_join_stage.review",return_value={"accepted":False}):
                with self.assertRaises(ValueError):
                    stage(p,d/"rejected.json",pin)
            self.assertFalse((d/"rejected.json").exists())

    def test_limits_and_cli(self):
        p=plan([0,0],[0.,0.])
        with patch("mixed_numeric_join_stage.MAX_PAIRS",3):
            with self.assertRaises(ValueError):
                list(integer_pairs(p))
        p["right"][-1]["id"]=p["right"][0]["id"]
        with self.assertRaises(ValueError):
            list(integer_pairs(p))
        with tempfile.TemporaryDirectory() as directory:
            d=Path(directory);p=d/"plan.json";out=d/"out.json"
            p.write_text(json.dumps(plan([1],[0.5])))
            pin=hashlib.sha256(p.read_bytes()).hexdigest()
            cmd=[sys.executable,"-S",str(SCRIPT),str(p),str(out),"--plan-sha256",pin]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            self.assertEqual(json.loads(out.read_bytes()),[["l0",None]])
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
