import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from directed_route_receipt import review,review_many
from shortest_path_receipt import distances
ROOT=Path(__file__).resolve().parent

class RouteBatchTest(unittest.TestCase):
    def test_real_captured_rosters(self):
        cap=json.loads((ROOT/"directed-route-observed.json").read_text())
        counts={}
        for i,g in enumerate(cap["graphs"]):
            for method in ("explicit_callback","target_callback","target_attribute"):
                rows=[r for r in cap["cases"] if r["graph_id"]==i and r["method"]==method]
                plan={"graph":g,"queries":[{"id":f'{r["source"]}-{r["target"]}',"source":r["source"],"target":r["target"]} for r in rows]}
                delivered=[{"id":q["id"],"path":r["path"],"cost":r["cost"]} for q,r in zip(plan["queries"],rows)]
                with patch("directed_route_receipt.distances",wraps=distances) as calc:
                    found=review_many(plan,list(reversed(delivered)))
                    self.assertEqual(calc.call_count,1)
                self.assertEqual(found["rows"],[{"id":q["id"],**review(g,q["source"],q["target"],r["path"],r["cost"])} for q,r in zip(plan["queries"],rows)])
                counts[method]=counts.get(method,0)+sum(not r["match"] for r in found["rows"])
        self.assertEqual(counts,{"explicit_callback":0,"target_callback":86,"target_attribute":0})
    def test_complete_roster_and_no_duplicate_credit(self):
        p={"graph":[[0,2],[3,0]],"queries":[{"id":"a","source":0,"target":1},{"id":"b","source":1,"target":0}]}
        a={"id":"a","path":[0,1],"cost":2};b={"id":"b","path":[1,0],"cost":3}
        self.assertTrue(review_many(p,[a,b])["match"])
        r=review_many(p,[a,a,{"id":"c","path":[1,0],"cost":3}])
        self.assertEqual((r["missing"],r["extra"],r["duplicates"],r["checked"]),(["b"],["c"],["a"],0))
        self.assertFalse(r["match"])
        with self.assertRaises(ValueError):review_many({**p,"queries":[p["queries"][0]]*2},[a,b])
    def test_batch_cli(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"p.json";o=Path(td)/"o.json"
            p.write_text(json.dumps({"graph":[[0,2],[3,0]],"queries":[{"id":"a","source":0,"target":1}]}),encoding="utf8")
            pin=hashlib.sha256(p.read_bytes()).hexdigest()
            for delivered,code in [([{"id":"a","path":[0,1],"cost":2}],0),([],1),([{"id":"a","path":[0,1],"cost":3}],1)]:
                o.write_text(json.dumps(delivered),encoding="utf8");before=o.read_bytes()
                r=subprocess.run([sys.executable,"-S","-B",str(ROOT/"directed_route_receipt.py"),str(p),str(o),"--require-plan-sha256",pin,"--batch"],capture_output=True,timeout=5)
                self.assertEqual(r.returncode,code,r.stderr);self.assertEqual(o.read_bytes(),before)
