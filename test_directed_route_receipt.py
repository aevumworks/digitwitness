import hashlib,json,sys,subprocess,tempfile,unittest,collections
from pathlib import Path
from directed_route_receipt import review
from directed_route_replay import graphs
from test_shortest_path_receipt import bellman

ROOT=Path(__file__).resolve().parent
class DirectedRouteTest(unittest.TestCase):
    def test_native_capture_independent_route_cost(self):
        capture=json.loads((ROOT/"directed-route-observed.json").read_text())
        self.assertEqual(capture["graphs"],list(graphs()))
        seen=set();counts=collections.defaultdict(lambda:[0,0,0,0])
        for row in capture["cases"]:
            key=tuple(row[k] for k in ("graph_id","source","target","method"))
            self.assertNotIn(key,seen);seen.add(key)
            g=capture["graphs"][key[0]]
            r=review(g,key[1],key[2],row["path"],row["cost"])
            self.assertEqual(r["optimal_cost"],bellman(g)[key[1]][key[2]])
            a=counts[key[3]];a[0]+=1;a[1]+=not r["match"];a[2]+=not r["cost_matches_route"];a[3]+=not r["route_optimal"]
        self.assertEqual(seen,{(i,s,t,m) for i,g in enumerate(graphs()) for s in range(len(g)) for t in range(len(g)) if s!=t for m in ("explicit_callback","target_callback","target_attribute")})
        self.assertEqual(dict(counts),{"explicit_callback":[94,0,0,0],"target_callback":[94,86,84,37],"target_attribute":[94,0,0,0]})
    def test_valid_alternate_tie_and_unreachable(self):
        g=[[0,1,2],[0,0,1],[0,0,0]]
        for route in ([0,2],[0,1,2]):self.assertTrue(review(g,0,2,route,2)["match"])
        self.assertTrue(review(g,2,0,None,None)["match"])
        self.assertFalse(review(g,0,2,[0,2],1)["match"])
        self.assertFalse(review(g,2,0,[2,0],0)["valid_route"])
    def test_cli(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"plan.json";o=Path(td)/"delivery.json"
            p.write_text(json.dumps({"graph":[[0,1,3],[1,0,1],[1,1,0]],"source":0,"target":2}),encoding="utf8")
            pin=hashlib.sha256(p.read_bytes()).hexdigest()
            for route,cost,code in [([0,1,2],2,0),([0,2],1,1),([0,2],3,1)]:
                o.write_text(json.dumps({"path":route,"cost":cost}),encoding="utf8")
                before=o.read_bytes()
                for approval,expected in ((pin,code),("0"*64,2)):
                    r=subprocess.run([sys.executable,"-S","-B",str(ROOT/"directed_route_receipt.py"),str(p),str(o),"--require-plan-sha256",approval],capture_output=True,timeout=5)
                    self.assertEqual(r.returncode,expected,r.stderr)
                    self.assertEqual(o.read_bytes(),before)
