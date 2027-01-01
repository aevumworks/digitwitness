import json
import tempfile
from pathlib import Path
import subprocess
import sys
import unittest
from causal_label_receipt import review

class CausalLabelTests(unittest.TestCase):
    def test_shared_eos(self):
        r=review([[2,1,1]],[[1,1,0]],[[1,1,0]],[[2,-100,-100]],1)
        self.assertEqual(r['mismatches']['lost_eos'],1)
        self.assertEqual(r['expected_eos_targets'],1)
    def test_prompt_and_wrong(self):
        r=review([[2,1,3]],[[1,1,1]],[[0,1,1]],[[2,1,2]],1)
        self.assertEqual(r['mismatches']['unexpected_supervision'],1)
        self.assertEqual(r['mismatches']['wrong_target_id'],1)
    def test_validation(self):
        for ids,att,sup,labels in [([[1]],[[0]],[[1]],[[-100]]),([[True]],[[1]],[[1]],[[1]]),([[1,2]],[[1]],[[1]],[[1]])]:
            with self.assertRaises(ValueError):review(ids,att,sup,labels,1)
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'batch.json'
            obj={'input_ids':[[2,1,1]],'attention_mask':[[1,1,0]],'supervised_mask':[[0,1,0]],'labels':[[-100,1,-100]],'eos_id':1}
            raw=json.dumps(obj).encode();path.write_bytes(raw)
            cmd=[sys.executable,'-S','-B',str(Path(__file__).with_name('causal_label_receipt.py')),str(path)]
            p=subprocess.run(cmd,capture_output=True);self.assertEqual(p.returncode,0)
            self.assertEqual(json.loads(p.stdout)['expected_eos_targets'],1)
            self.assertEqual(path.read_bytes(),raw)
