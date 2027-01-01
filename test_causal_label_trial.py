import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from build_causal_label_trial import build
ROOT=Path(__file__).parent
PACKAGE=ROOT/'examples/causal-label/causal-label.pyz'
class CausalTrialTests(unittest.TestCase):
    def test_rebuild_and_isolated_demo(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'test.pyz';build(p);self.assertEqual(p.read_bytes(),PACKAGE.read_bytes())
            r=json.loads(subprocess.check_output([sys.executable,'-S','-B',str(p),'--demo'],cwd=td))
            self.assertEqual([x['matches'] for x in r['reports']],[False,True])
            self.assertGreater(r['reports'][0]['mismatches']['lost_eos'],0)
            self.assertGreater(r['reports'][0]['mismatches']['unexpected_supervision'],0)
    def test_package_uses_same_cli(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);p=d/'batch.json';p.write_text(json.dumps({'input_ids':[[2,1]],'attention_mask':[[1,1]],'supervised_mask':[[0,1]],'labels':[[-100,1]],'eos_id':1}))
            r=subprocess.run([sys.executable,'-S','-B',str(PACKAGE),str(p)],cwd=td,capture_output=True)
            self.assertEqual(r.returncode,0);self.assertTrue(json.loads(r.stdout)['matches'])
