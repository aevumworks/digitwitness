import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from wallclock_receipt import review_one, review, reject_pairs

class WallClockTests(unittest.TestCase):
    def test_same_instant_wrong_zone(self):
        t='2024-03-01T12:00:00Z'
        for s in ['2024-03-01 12:00:00 +00','2024-03-01T12:00:00Z']:
            r=review_one(t,330,s)
            self.assertTrue(r['instant_preserved'])
            self.assertFalse(r['accepted'])
        for s in ['2024-03-01 17:30:00 +05:30','2024-03-01T17:30:00+0530']:
            self.assertTrue(review_one(t,330,s)['accepted'])

    def test_fold_and_day_boundary(self):
        a='2024-11-03T05:30:00Z'; b='2024-11-03T06:30:00Z'
        first='2024-11-03 01:30:00 -04'; second='2024-11-03 01:30:00 -05'
        self.assertTrue(review_one(a,-240,first)['accepted'])
        self.assertTrue(review_one(b,-300,second)['accepted'])
        wrong=review_one(a,-240,second)
        self.assertTrue(wrong['clock_preserved'])
        self.assertFalse(wrong['instant_preserved'])
        self.assertTrue(review_one('2024-12-31T23:59:59Z',345,'2025-01-01 05:44:59 +05:45')['accepted'])

    def test_invalid(self):
        for label in ['2024-01-01 00:00:00 -00','2024-01-01 00:00:00 +0160','2024-01-01 00:00:00 +24','invalid']:
            with self.assertRaises(ValueError):review_one('2024-01-01T00:00:00Z',0,label)
        with self.assertRaises(ValueError):review_one('2024-01-01T00:00:00Z',True,'2024-01-01 00:00:00 +00')

    def test_roster_cli(self):
        a=[{'id':'a','utc':'2024-01-01T00:00:00Z','offset_minutes':540},
           {'id':'b','utc':'2024-01-01T00:00:00Z','offset_minutes':0}]
        good=[{'id':'b','label':'2024-01-01 00:00:00 +00'},
              {'id':'a','label':'2024-01-01 09:00:00 +09'}]
        self.assertTrue(review(a,good)['accepted'])
        self.assertFalse(review(a,good[:1])['accepted'])
        with self.assertRaises(ValueError): review(a,good+[good[0]])
        with self.assertRaises(ValueError): review([],[])
        with self.assertRaises(ValueError): json.loads('{"id":"a","id":"b"}',object_pairs_hook=reject_pairs)
        with tempfile.TemporaryDirectory() as d:
            x=Path(d)/'approved.json'; y=Path(d)/'delivered.json'
            x.write_text(json.dumps(a),encoding='utf8')
            pin=hashlib.sha256(x.read_bytes()).hexdigest()
            def run(rows,digest):
                y.write_text(json.dumps(rows),encoding='utf8')
                before=(x.read_bytes(),y.read_bytes())
                p=subprocess.run([sys.executable,'-S','-B',str(Path(__file__).with_name('wallclock_receipt.py')),str(x),str(y),'--require-approved-sha256',digest],capture_output=True,text=True)
                self.assertEqual(before,(x.read_bytes(),y.read_bytes()))
                return p.returncode
            self.assertEqual(run(good,pin),0)
            self.assertEqual(run(good[:1],pin),1)
            self.assertEqual(run(good,'0'*64),2)
