import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from discrete_quantile_receipt import expected,review

ROOT=Path(__file__).resolve().parent
PINS={
 "discrete-quantile-144-observed.json":"7f38b3d2bc2065b0d4403e5dfa3f2f8a9b31370c1e316674c567a60152aeaff7",
 "discrete-quantile-201-observed.json":"e981cf211c3ef103799f79bce99618de8f1bc0054a3bbc9434710b06d7d41f89",
}
def plan(q="0.5",order="asc"):
    return dict(values=[1,3,7,9,None],fraction=q,order=order)

class DiscreteQuantileTests(unittest.TestCase):
    def test_rank_direction_boundary(self):
        self.assertEqual(expected(plan()),3)
        self.assertEqual(expected(plan(order="desc")),7)
        self.assertEqual(expected(plan("0","desc")),9)
        self.assertEqual(expected(plan("1","desc")),1)
        self.assertEqual(expected(plan("0.250000000000000001")),3)
        self.assertEqual(expected(dict(plan(),values=[3,3,8,None])),3)
    def test_honest_null_and_error(self):
        p=dict(plan(),values=[None])
        self.assertTrue(review(p,dict(status="ok",value=None))["matched"])
        self.assertFalse(review(p,dict(status="error",value=None))["matched"])
        self.assertFalse(review(plan(),dict(status="ok",value="3"))["matched"])
        self.assertFalse(review(plan(),dict(status="ok",value=True))["matched"])
    def test_invalid(self):
        for q in ("-0.1","1.1","1e-3","0.1234567890123456789",0.5):
            with self.subTest(q=q),self.assertRaises(ValueError):expected(plan(q))
        with self.assertRaises(ValueError):expected(dict(plan(),values=[True]))
        with self.assertRaises(ValueError):expected(plan(order="unknown"))
    def test_pinned_native_reports(self):
        for f,pin in PINS.items():
            raw=(ROOT/f).read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            r=json.loads(raw);c=r["counts"]
            self.assertEqual(sum(v["calls"] for v in c.values()),560)
            self.assertEqual(sum(v["binder_error"] for v in c.values()),140)
            self.assertEqual(sum(v["wrong"] for v in c.values()),10 if r["duckdb"]=="1.4.4" else 0)
            for e in r["examples"]+r["wrong_examples"]:
                self.assertEqual(expected(e["plan"]),e["expected"])
                self.assertFalse(review(e["plan"],e["observed"])["matched"])
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"批准 分位数.json";o=Path(d)/"实际 分位数.json"
            raw=json.dumps(plan()).encode();p.write_bytes(raw)
            cmd=[sys.executable,"-S","-B",str(ROOT/"discrete_quantile_receipt.py"),str(p),str(o),"--plan-sha256",hashlib.sha256(raw).hexdigest()]
            o.write_text(json.dumps(dict(status="ok",value=3)),encoding="utf8")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            o.write_text(json.dumps(dict(status="error",value=None)),encoding="utf8")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            p.write_bytes(raw+b" ")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)

    def test_batch_independent_oracle(self):
        from discrete_quantile_receipt import expected_batch
        from decimal import Decimal,ROUND_CEILING
        import itertools
        queries=[dict(id=f"{o}:{f}",order=o,fraction=f) for o in ("asc","desc")
                 for f in ("0","0.000000000000000001","0.25","0.250000000000000001",
                           "0.5","0.75","0.999999999999999999","1")]
        for n in range(5):
            for xs in itertools.product([None,-2**63,2**63-1,3,0],repeat=n):
                wants=expected_batch({"values":list(xs),"queries":queries})
                for q in queries:
                    s=sorted((x for x in xs if x is not None),reverse=q["order"]=="desc")
                    at=max(0,int((Decimal(q["fraction"])*len(s)).to_integral_value(rounding=ROUND_CEILING))-1)
                    self.assertEqual(wants[q["id"]],s[at] if s else None)

    def test_batch_roster_and_exact_results(self):
        from discrete_quantile_receipt import expected_batch,review_batch
        q=[dict(id="ascending",fraction="0.5",order="asc"),dict(id="下降",fraction="0.5",order="desc")]
        p={"values":[1,3,7,9,None],"queries":q}
        obs={"下降":{"status":"ok","value":7},"ascending":{"status":"ok","value":3}}
        self.assertTrue(review_batch(p,obs)["matched"])
        wrong={**obs,"下降":{"status":"error","value":None}}
        self.assertEqual(review_batch(p,wrong)["results"][1]["reason"],"execution_error")
        self.assertFalse(review_batch(p,wrong)["matched"])
        missing=review_batch(p,{"ascending":obs["ascending"],"other":obs["下降"]})
        self.assertEqual(missing["results"][1]["reason"],"missing_result")
        self.assertEqual(missing["unexpected"],["other"])
        self.assertFalse(missing["matched"])
        self.assertTrue(review_batch({"values":[None],"queries":q},
                                    {i["id"]:{"status":"ok","value":None} for i in q})["matched"])
        for plan in ({**p,"queries":[]},{**p,"queries":[q[0],q[0]]},
                     {**p,"queries":[{**q[0],"id":""}]},
                     {**p,"queries":[{**q[0],"fraction":"1e-3"}]},
                     {**p,"values":[True]},{**p,"values":[2**63]}):
            with self.assertRaises(ValueError):expected_batch(plan)

    def test_batch_cli_pinned(self):
        p={"values":[1,3,7,9],"queries":[{"id":"A","fraction":"0.5","order":"asc"},
                                             {"id":"B","fraction":"0.5","order":"desc"}]}
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"plan.json",Path(d)/"seen.json"
            raw=json.dumps(p).encode();a.write_bytes(raw)
            cmd=[sys.executable,"-S","-B",str(ROOT/"discrete_quantile_receipt.py"),str(a),str(b),
                 "--batch","--plan-sha256",hashlib.sha256(raw).hexdigest()]
            for observed,code in [
                ({"A":{"status":"ok","value":3},"B":{"status":"ok","value":7}},0),
                ({"A":{"status":"ok","value":7},"B":{"status":"ok","value":3}},1),
                ({"A":{"status":"ok","value":3}},1)]:
                b.write_text(json.dumps(observed))
                r=subprocess.run(cmd,capture_output=True,text=True)
                self.assertEqual(r.returncode,code,r.stderr)
            b.write_text('{"A":{"status":"ok","value":3},"A":{"status":"ok","value":3}}')
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
