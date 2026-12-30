import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from ns_window_captured_review import CAPTURES, ROOT, compare

class CapturedReview(unittest.TestCase):
    def test_fresh_independent_review(self):
        r = compare()
        self.assertEqual(r['cases_per_version'], 80)
        self.assertEqual(r['counts']['2.2.3'], {'exact':36,'different':20,'earlier_offset_error':24})
        self.assertEqual(r['counts']['3.1.2'], {'exact':36,'different':12,'earlier_offset_error':24,'bounds_error':8})
        self.assertEqual(len(r['changed_cases']), 8)
        for c in r['changed_cases']:
            self.assertEqual(c['before']['outcome'], 'different')
            self.assertEqual(c['after']['outcome'], 'bounds_error')
            self.assertNotIn('observed', c['after'])
    def test_pins_and_cli(self):
        with tempfile.TemporaryDirectory(prefix='数据 review ') as td:
            p = Path(td)
            for name, _ in CAPTURES.values():
                shutil.copyfile(ROOT/name,p/name)
            self.assertEqual(compare(p),compare())
            name = next(iter(CAPTURES.values()))[0]
            with (p/name).open('ab') as f:
                f.write(b' ')
            with self.assertRaises(ValueError):
                compare(p)
        r = subprocess.run([sys.executable,'-S','-B',str(ROOT/'ns_window_captured_review.py')],capture_output=True,check=True)
        self.assertEqual(json.loads(r.stdout),compare())

if __name__ == '__main__':
    unittest.main()
