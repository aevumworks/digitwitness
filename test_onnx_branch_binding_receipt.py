import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from onnx_branch_binding_receipt import expected,review
ROOT=Path(__file__).resolve().parent
PINS={
 "onnx-branch-123-observed.json":"71a5ed0350c13f9decafe8547f50e53a63fea22b4f581ae7dd5de15325cf005d",
 "onnx-branch-124-observed.json":"e494b18d9a717338a0832c3076fa8157c4c9ae0e0c3191cb017e062c5281fec7",
}
def plan():
    return dict(inputs={"x":2,"y":7},initializers={"p_x":7,"p_y":2},then=["p_x","p_y"],**{"else":["x","y"]},prefix="p_",rename_nodes=True)

class BranchTests(unittest.TestCase):
    def test_checker_pass_is_not_binding_acceptance(self):
        p=plan();want=expected(p);self.assertEqual(want["results"],[5,-5])
        self.assertTrue(review(p,want)["matched"])
        obs=dict(want,then_inputs=["p_x","p_y"],results=[-5,-5])
        actual=review(p,obs)
        self.assertFalse(actual["matched"]);self.assertEqual(len(actual["changed_roles"]),2)
        self.assertEqual(actual["changed_roles"][0]["observed"],"input")
    def test_node_name_flag_and_invalid_plan(self):
        p=dict(plan(),rename_nodes=False);self.assertEqual(expected(p)["node_names"],["outer","yes_sub","no_sub"])
        with self.assertRaises(ValueError):expected(dict(p,then=["x","unknown"]))
        with self.assertRaises(ValueError):expected(dict(p,inputs={"p_x":1,"y":7}))
        self.assertFalse(review(p,dict(expected(p),checker=False,results=None))["matched"])
    def test_pinned_native_evidence(self):
        for f,pin in PINS.items():
            raw=(ROOT/f).read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            r=json.loads(raw);c=r["counts"]
            self.assertEqual(sum(x["cases"] for x in c.values()),48)
            self.assertEqual(sum(x["checker_pass"] for x in c.values()),6)
            self.assertEqual(sum(x["semantic_change"] for x in c.values()),6)
            self.assertEqual(sum(x["explicit_control_pass"] for x in c.values()),48)
            self.assertEqual(sum(x["receipt_pass"] for x in c.values()),0)
            for e in r["examples"]+r["semantic_examples"]:
                self.assertEqual(review(e["plan"],e["observed"]),e["receipt"])
                self.assertFalse(e["receipt"]["matched"])
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"批准 图.json";o=Path(d)/"实际 图.json"
            raw=json.dumps(plan()).encode();p.write_bytes(raw)
            cmd=[sys.executable,"-S","-B",str(ROOT/"onnx_branch_binding_receipt.py"),str(p),str(o),"--plan-sha256",hashlib.sha256(raw).hexdigest()]
            o.write_text(json.dumps(expected(plan())),encoding="utf8")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            o.write_text(json.dumps(dict(expected(plan()),checker=False,results=None)),encoding="utf8")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            p.write_bytes(raw+b" ")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
