import hashlib,json,pathlib,subprocess,sys,tempfile,unittest
from absolute_tolerance_receipt import within,review

class TestAbs(unittest.TestCase):
    def test_exact_boundary(self):
        n=2**53
        self.assertFalse(within(float(n),n+1,0));self.assertTrue(within(float(n),n+3,3))
        self.assertEqual(within(float(-n),-n-1,0),within(-n,-n-1,0))
    def test_exact_binary_fraction(self):
        self.assertTrue(within(.5,1,.5));self.assertFalse(within(.5,1,.49999999999999994));self.assertTrue(within(0.,-0.,0))
    def test_invalid(self):
        for args in ((1,2,-1),(True,1,0),(float('nan'),0,0),(0,0,float('inf')),(2**5000,0,0)):
            with self.subTest(args=args),self.assertRaises(ValueError):within(*args)
    def test_roster(self):
        p=[dict(id='x',expected=float(2**53),actual=2**53+1,absolute=0)]
        self.assertEqual(review(p,[dict(id='x',accepted=True)])['false_accepts'],1)
        with self.assertRaises(ValueError):review(p,[dict(id='y',accepted=True)])
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            a=pathlib.Path(d)/'p.json';b=pathlib.Path(d)/'o.json';a.write_text(json.dumps([dict(id='x',expected=float(2**53),actual=2**53+1,absolute=0)]));pin=hashlib.sha256(a.read_bytes()).hexdigest()
            for actual,expected in ((False,0),(True,1)):
                b.write_text(json.dumps([dict(id='x',accepted=actual)]));p=subprocess.run([sys.executable,'-S','-B','absolute_tolerance_receipt.py',str(a),str(b),'--plan-sha256',pin],capture_output=True)
                self.assertEqual(p.returncode,expected,p.stderr)
    def test_pinned_examples(self):
        from absolute_tolerance_receipt import read
        root=pathlib.Path(__file__).resolve().parent/'examples/absolute-tolerance'
        plan=read(root/'plan.json','7508dcd5600856a77a2172a2cf6bdc479091b21f6d698ceea123aba05dc55e1f')
        bad=review(plan,read(root/'pytest-920.json'));good=review(plan,read(root/'exact-reference.json'))
        self.assertEqual((bad['false_accepts'],bad['false_rejects']),(1,1));self.assertTrue(good['matched'])
