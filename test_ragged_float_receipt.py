import hashlib,json,pathlib,subprocess,sys,tempfile,unittest
from ragged_float_receipt import review

class Ragged(unittest.TestCase):
    def test_length(self):
        for a,b in (([[1.]],[[1.,1.]]),([[1.,1.]],[[1.]])):
            r=review(a,b);self.assertFalse(r['ok']);self.assertEqual(len(r['length_differences']),1)
    def test_null_and_empty(self):
        self.assertFalse(review([None],[[]])['ok']);self.assertFalse(review([[None]],[[0.]])['ok']);self.assertTrue(review([None,[],[None,1.]],[None,[],[None,1.]])['ok'])
    def test_order_and_bits(self):
        self.assertFalse(review([[1.,2.]],[[2.,1.]])['ok']);self.assertFalse(review([[0.]],[[-0.]])['ok']);self.assertFalse(review([[1.]],[[1.],[]])['ok'])
    def test_invalid(self):
        for a in ([1],[[1]],[[True]],[[float('inf')]],[[float('nan')]]):
            with self.subTest(a=a),self.assertRaises(ValueError):review(a,a)
    def test_actual_cli(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);a=root/'a.json';b=root/'b.json';a.write_text('[[1.0]]');pin=hashlib.sha256(a.read_bytes()).hexdigest()
            for output,code in [('[[1.0]]',0),('[[1.0,1.0]]',1),('[[1]]',2)]:
                b.write_text(output);p=subprocess.run([sys.executable,'-S','-B','ragged_float_receipt.py',str(a),str(b),'--approved-sha256',pin],capture_output=True);self.assertEqual(p.returncode,code,p.stderr)
