import hashlib
import json
from pathlib import Path
import random
import statistics
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from timetz_mad_receipt import utc_us, mad, review

class TimeMADTests(unittest.TestCase):
    def test_equal_instants_and_linear(self):
        self.assertEqual(utc_us('10:00:00+01:00'),utc_us('09:00:00Z'))
        self.assertEqual(mad(['10:00:00+00:00','10:00:00+01:00','10:00:00+02:00']),3600000000)
        self.assertTrue(review(['10:00:00+00:00','10:00:00+01:00','10:00:00+02:00'],3600000000)['accepted'])
        self.assertFalse(review(['10:00:00+00:00','10:00:00+01:00','10:00:00+02:00'],3600)['accepted'])

    def test_seeded_fractional(self):
        rng=random.Random(20270102)
        for _ in range(400):
            values=[rng.randrange(1000) for __ in range(rng.randrange(1,16))]
            center=statistics.median(map(Fraction,values))
            expected=statistics.median(abs(x-center) for x in values)
            self.assertEqual(mad([f'10:00:00.{x:06d}Z' for x in values]),expected)
        self.assertEqual(mad(['10:00:00.000000Z','10:00:00.000001Z']),Fraction(1,2))
        self.assertFalse(review(['10:00:00.000000Z','10:00:00.000001Z'],1)['accepted'])

    def test_invalid(self):
        for s in ['00:00:00+01:00','23:59:59-01:00','10:00:00-00:00','25:00:00Z','10:00:60Z','10:00:00+01:60','10:00:00.0000001Z']:
            with self.assertRaises(ValueError):utc_us(s)
        with self.assertRaises(ValueError):mad([])
        with self.assertRaises(ValueError):review(['10:00:00Z'],True)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/'a.json';b=Path(d)/'b.json'
            a.write_text(json.dumps({'labels':['10:00:00Z','10:00:00+01:00','10:00:00+02:00']}))
            pin=hashlib.sha256(a.read_bytes()).hexdigest()
            def run(value,expected_pin=pin):
                b.write_text(json.dumps({'mad_us':value}))
                before=a.read_bytes(),b.read_bytes()
                p=subprocess.run([sys.executable,'-S','-B',str(Path(__file__).with_name('timetz_mad_receipt.py')),str(a),str(b),'--require-approved-sha256',expected_pin],capture_output=True)
                self.assertEqual((a.read_bytes(),b.read_bytes()),before)
                return p.returncode
            self.assertEqual(run(3600000000),0)
            self.assertEqual(run(3600),1)
            self.assertEqual(run(3600000000,'0'*64),2)
