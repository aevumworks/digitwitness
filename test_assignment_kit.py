import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).parent
PIN="3366635a910799cee6cd274d1133ca45db3d2b3b400c27bc6e3bea56d62943c2"
KIT="127be208f17aa990c75f2636e6fdfdfdaadcc482d6991f93c3e310e0b2f3a2f4"

class PortableTests(unittest.TestCase):
    def test_detached(self):
        with tempfile.TemporaryDirectory() as folder:
            d=Path(folder)
            for name in ("assignment-kit.pyz","plan.json"):
                (d/name).write_bytes((ROOT/"assignment-demo"/name).read_bytes())
            self.assertEqual(hashlib.sha256((d/"assignment-kit.pyz").read_bytes()).hexdigest(),KIT)
            def call(*args):
                return subprocess.run([sys.executable,"-I","-S","assignment-kit.pyz",*args],cwd=d,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            produced=call("solve","plan.json","--sha256",PIN)
            self.assertEqual(produced.returncode,0,produced.stderr)
            (d/"certificate.json").write_bytes(produced.stdout)
            r=call("check","plan.json","certificate.json","--sha256",PIN)
            self.assertEqual(r.returncode,0);self.assertEqual(json.loads(r.stdout)["maximum_cardinality"],2)
            bad=json.loads(produced.stdout);bad["assignment"]["flex"]="A"
            (d/"bad.json").write_text(json.dumps(bad))
            self.assertEqual(call("check","plan.json","bad.json","--sha256",PIN).returncode,1)
            self.assertEqual(call("solve","plan.json","--sha256","0"*64).returncode,2)
            self.assertEqual(call("check","plan.json","certificate.json","--sha256","0"*64).returncode,2)
if __name__=="__main__":unittest.main()
