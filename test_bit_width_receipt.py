import json
import subprocess
import sys
import unittest
from pathlib import Path
from bit_width_receipt import encode,review
class BitWidthTests(unittest.TestCase):
    def test_zero_width(self):
        for width in [-1,0]:
            with self.assertRaises(ValueError):encode(0,width,'unsigned')
    def test_signed_policy(self):
        self.assertEqual(encode(-128,8,'signed'),'10000000')
        self.assertEqual(encode(255,8,'unsigned'),'11111111')
        with self.assertRaises(ValueError):encode(128,8,'signed')
        with self.assertRaises(ValueError):encode(-1,8,'unsigned')
    def test_same_shape_wrong_value(self):
        self.assertEqual(review(2,4,'unsigned','0011')['status'],'wrong_bits')
        self.assertEqual(review(2,4,'unsigned','10')['status'],'invalid_bitstring_shape')
    def test_cli(self):
        cmd=[sys.executable,'-S','-B',str(Path(__file__).with_name('bit_width_receipt.py')),'--value','0','--width','0','--mode','unsigned','--observed','0']
        r=subprocess.run(cmd,capture_output=True);self.assertEqual(r.returncode,1)
        self.assertEqual(json.loads(r.stdout)['status'],'invalid_width_or_value')
