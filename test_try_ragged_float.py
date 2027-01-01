import hashlib,json,pathlib,shutil,subprocess,sys,tempfile,unittest
from try_ragged_float import ROOT,run

class TestFixedTrial(unittest.TestCase):
    def test_fixed_cases(self):
        r=run();self.assertEqual((r['matched'],r['mismatched']),(1,5));self.assertEqual(r['route'],'pinned-json-replay')
        self.assertEqual(r['results'][1]['length_differences'],[[0,1,2]])
        self.assertEqual(r['results'][2]['value_differences'],[[0,0]])
        self.assertEqual(r['results'][3]['null_rows'],[0])
        self.assertEqual(r['results'][4]['length_differences'],[[0,1,0]])
        self.assertEqual(r['results'][5]['actual_rows'],0)
    def test_changed_file_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)/'fixtures';shutil.copytree(ROOT,root)
            for name in ('repeated-sample.parquet','approved.json','manifest.json'):
                path=root/name;original=path.read_bytes();path.write_bytes(original+b' ')
                with self.subTest(name=name),self.assertRaisesRegex(ValueError,'digest mismatch'):run(root)
                path.write_bytes(original)
    def test_cli_readonly(self):
        before={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in ROOT.iterdir()}
        p=subprocess.run([sys.executable,'-S','-B','try_ragged_float.py'],capture_output=True)
        self.assertEqual(p.returncode,1,p.stderr);self.assertEqual(json.loads(p.stdout)['mismatched'],5)
        self.assertEqual(before,{x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in ROOT.iterdir()})
