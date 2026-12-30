import copy,hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from axis_alignment_receipt import review
P={"scale":"log","parent_limits":[1,100],"display_bounds_px":[20,220],"anchors":[{"parent_value":1,"secondary_value":2},{"parent_value":10,"secondary_value":20},{"parent_value":100,"secondary_value":200}],"tolerance_px":.5}
O=[{"secondary_value":2,"center_px":20},{"secondary_value":20,"center_px":120},{"secondary_value":200,"center_px":220}]
class AlignmentTests(unittest.TestCase):
    def test_geometry_and_roster(self):
        self.assertTrue(review(P,O)["matched"])
        self.assertTrue(review(P,O[::-1])["matched"])
        for v in (O[:2],O+[{"secondary_value":201,"center_px":220}], [O[0],dict(O[1],center_px=121),O[2]]):
            self.assertFalse(review(P,v)["matched"])
        self.assertTrue(review(P,[O[0],dict(O[1],center_px=120.5),O[2]])["matched"])
        inv=dict(P,parent_limits=[100,1])
        self.assertTrue(review(inv,[dict(t,center_px=240-t["center_px"]) for t in O])["matched"])
    def test_invalid_inputs(self):
        for plan in (dict(P,parent_limits=[0,100]),dict(P,parent_limits=[1,1]),dict(P,scale="custom"),dict(P,tolerance_px=-1),dict(P,display_bounds_px=[5,5]),dict(P,anchors=P["anchors"]+P["anchors"][:1])):
            with self.assertRaises(ValueError):review(plan,O)
        for observed in (O+O[:1],[dict(O[0],center_px=float("nan"))],[dict(O[0],center_px=True)],[dict(O[0],secondary_value=2**53+1)]):
            with self.assertRaises(ValueError):review(P,observed)
    def test_cli_pin_and_duplicate_json(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"plan";o=Path(d)/"observed";p.write_text(json.dumps(P));o.write_text(json.dumps(O))
            pin=hashlib.sha256(p.read_bytes()).hexdigest()
            def run(h):return subprocess.run([sys.executable,"-S","-B","axis_alignment_receipt.py",str(p),str(o),"--require-plan-sha256",h],capture_output=True)
            self.assertEqual(run(pin).returncode,0)
            self.assertEqual(run("0"*64).returncode,2)
            o.write_text("[]");self.assertEqual(run(pin).returncode,1)
            o.write_text('[{"secondary_value":1,"secondary_value":2,"center_px":3}]');self.assertEqual(run(pin).returncode,2)
if __name__=="__main__":unittest.main()
