import copy,json,unittest,hashlib,sys,subprocess
from pathlib import Path
from mincost_certificate import derive,review
class MinCostTest(unittest.TestCase):
    def test_native_roster(self):
        for tag in ("361","370"):
            rows=json.loads(Path(__file__).with_name(f"mincost-{tag}-observed.json").read_text())["observations"]
            self.assertEqual(len(rows),24)
            self.assertEqual(len({(r["case"],r["algorithm"]) for r in rows}),24)
            for r in rows:
                self.assertEqual(review(r["plan"],r["certificate"]),r["report"])
                self.assertTrue(r["report"]["accepted"])
                self.assertEqual(r["report"]["cost"],r["oracle"])
    def test_suboptimal(self):
        p=dict(demands={"a":-1,"b":0,"c":1},edges=[
            dict(u="a",v="b",capacity=1,cost=1),dict(u="b",v="c",capacity=1,cost=1),dict(u="a",v="c",capacity=1,cost=5)])
        rows=[dict(u="a",v="b",flow=1),dict(u="b",v="c",flow=1),dict(u="a",v="c",flow=0)]
        c=dict(cost=2,flows=rows,potentials=derive(p,rows));self.assertTrue(review(p,c)["accepted"])
        bad=copy.deepcopy(c);bad["flows"]=[dict(u="a",v="b",flow=0),dict(u="b",v="c",flow=0),dict(u="a",v="c",flow=1)];bad["cost"]=5
        r=review(p,bad);self.assertFalse(r["accepted"]);self.assertEqual(r["imbalanced_nodes"],[]);self.assertTrue(r["negative_reduced_arcs"])
        with self.assertRaises(ValueError):derive(p,bad["flows"])
        c["cost"]+=1;self.assertFalse(review(p,c)["accepted"])
    def test_pinned_demo(self):
        d=Path(__file__).with_name("mincost-demo");p=d/"approved.json"
        args=[sys.executable,"-S","-B",str(Path(__file__).with_name("mincost_certificate.py")),str(p)]
        digest=hashlib.sha256(p.read_bytes()).hexdigest()
        for name,code in (("certificate.json",0),("wrong-cost.json",1)):
            r=subprocess.run(args+[str(d/name),"--sha256",digest],capture_output=True)
            self.assertEqual(r.returncode,code,r.stderr)
            self.assertEqual(json.loads(r.stdout)["accepted"],code==0)
        self.assertEqual(subprocess.run(args+[str(d/"certificate.json"),"--sha256",""],capture_output=True).returncode,2)
    def test_disconnected_negative_cycle(self):
        p=dict(demands={"a":0,"b":0,"c":0},edges=[dict(u="b",v="c",capacity=1,cost=-2),dict(u="c",v="b",capacity=1,cost=1)])
        f=[dict(u="b",v="c",flow=0),dict(u="c",v="b",flow=0)]
        with self.assertRaises(ValueError):derive(p,f)
        good=[dict(u="b",v="c",flow=1),dict(u="c",v="b",flow=1)]
        self.assertTrue(review(p,dict(cost=-1,flows=good,potentials=derive(p,good)))["accepted"])
