import copy,json,unittest
from pathlib import Path
from maxflow_certificate import review

class MaxFlowTest(unittest.TestCase):
    def test_native_roster(self):
        for tag in ("361","370"):
            rows=json.loads(Path(__file__).with_name(f"maxflow-{tag}-observed.json").read_text())["observations"]
            self.assertEqual(len(rows),60)
            self.assertEqual(len({(r['case'],r['algorithm']) for r in rows}),60)
            for r in rows:
                answer=review(r["plan"],r["certificate"])
                self.assertTrue(answer["accepted"])
                self.assertEqual(answer["value"],r["oracle"])
                self.assertEqual(answer,r["report"])
    def test_large_exact_and_corruptions(self):
        p={"nodes":["s","a","t"],"source":"s","sink":"t","edges":[{"u":"s","v":"a","capacity":2**53+1},{"u":"a","v":"t","capacity":2**53+1}]}
        valid={"value":2**53+1,"source_side":["s"],"flows":[{"u":"s","v":"a","flow":2**53+1},{"u":"a","v":"t","flow":2**53+1}]}
        self.assertTrue(review(p,valid)["accepted"])
        bad=copy.deepcopy(valid);bad["flows"][1]["flow"]-=1
        self.assertFalse(review(p,bad)["accepted"])
        bad=copy.deepcopy(valid);bad["value"]-=1
        for e in bad["flows"]:e["flow"]-=1
        r=review(p,bad);self.assertFalse(r["accepted"]);self.assertEqual(r["imbalanced_nodes"],[])
        bad=copy.deepcopy(valid);bad["flows"][0]["flow"]+=1
        self.assertTrue(review(p,bad)["capacity_violations"])
        bad=copy.deepcopy(valid);bad["source_side"]=["s","t"]
        with self.assertRaises(ValueError):review(p,bad)
        bad=copy.deepcopy(valid);bad["flows"].pop()
        with self.assertRaises(ValueError):review(p,bad)
