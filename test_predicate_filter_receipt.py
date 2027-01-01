import unittest
from predicate_filter_receipt import review,expected

def fixture(kind="coalesce_false_eq",excluded=None):
    return {"kind":kind,"target":1,"excluded":excluded,"rows":[
        {"id":4,"x":1},{"id":2,"x":None},{"id":3,"x":1},{"id":1,"x":0}]}


class FilterTest(unittest.TestCase):
    def test_identity(self):
        for p in (fixture(),fixture("nullif_eq",0)):
            self.assertEqual(expected(p),[3,4])
            self.assertTrue(review(p,{"ids":[3,4]})["matched"])
            r=review(p,{"ids":[2,3]})
            self.assertEqual((r["missing"],r["extra"]),([4],[2]))
            self.assertTrue(review(p,{"ids":[4,3]})["order_only"])
            with self.assertRaises(ValueError):review(p,{"ids":[3,3]})
    def test_guard(self):
        for kind,x in [("nullif_eq",1),("nullif_eq",None),("coalesce_false_eq",0)]:
            with self.assertRaises(ValueError):expected(fixture(kind,x))

    def test_actual_demo(self):
        from try_predicate_filter import trial
        self.assertTrue(trial()["demo_ok"])
    def test_cli(self):
        import hashlib,json,subprocess,sys,tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"p.json";a=Path(d)/"a.json"
            p.write_text(json.dumps(fixture()));a.write_text('{"ids":[3,4]}')
            before=p.read_bytes(),a.read_bytes()
            args=[sys.executable,"-S","-B","predicate_filter_receipt.py",str(p),str(a),"--plan-sha256"]
            for pin,code in [(hashlib.sha256(before[0]).hexdigest(),0),("0"*64,2)]:
                r=subprocess.run(args+[pin],capture_output=True,timeout=10)
                self.assertEqual(r.returncode,code,r.stderr)
            self.assertEqual(before,(p.read_bytes(),a.read_bytes()))
