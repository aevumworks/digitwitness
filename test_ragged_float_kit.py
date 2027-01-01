import hashlib,json,pathlib,subprocess,sys,tempfile,unittest,zipfile
from build_ragged_float_kit import build,FILES,FIXTURES,ROOT

class TestKit(unittest.TestCase):
    def test_exact_rebuild_and_extracted_run(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);kit=root/'trial.zip';build(kit)
            approved=ROOT/'examples/ragged-float-demo-kit.zip'
            self.assertEqual(kit.read_bytes(),approved.read_bytes())
            self.assertEqual(hashlib.sha256(kit.read_bytes()).hexdigest(), '1a7a14c3922934cebb8238c92e7eacb02390a46af25101b80f61189917d3e291')
            extracted=root/'extracted'
            with zipfile.ZipFile(kit) as z:
                self.assertEqual(sorted(z.namelist()),sorted((*FILES,*FIXTURES,'README.md')))
                z.extractall(extracted)
            p=subprocess.run([sys.executable,'-S','-B','try_ragged_float.py'],cwd=extracted,capture_output=True)
            self.assertEqual(p.returncode,1,p.stderr);self.assertEqual(json.loads(p.stdout)['mismatched'],5)
