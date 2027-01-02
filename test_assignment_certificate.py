import copy
import json
import unittest
from pathlib import Path
from assignment_certificate import compile_plan,review

HERE=Path(__file__).parent/"assignment-demo"
class AssignmentTests(unittest.TestCase):
    def setUp(self):
        self.plan=json.loads((HERE/"plan.json").read_text())
        self.cert=json.loads((HERE/"certificate.json").read_text())
    def test_pinned(self):
        r=review(self.plan,self.cert)
        self.assertTrue(r["accepted"])
        self.assertEqual((r["maximum_cardinality"],r["minimum_cost"],r["unassigned"]),(2,4,["overflow"]))
    def test_wrong_projection(self):
        self.cert["assignment"]={"flex":"A","special":"B"}
        self.assertFalse(review(self.plan,self.cert)["accepted"])
    def test_low_cardinality(self):
        self.cert["maxflow"]["value"]=1
        self.assertFalse(review(self.plan,self.cert)["accepted"])
    def test_wrong_cost(self):
        self.cert["mincost"]["cost"]=3
        self.assertFalse(review(self.plan,self.cert)["accepted"])
    def test_eligibility_and_capacity_changes(self):
        plan=copy.deepcopy(self.plan);plan["workers"]["A"]=0
        self.assertFalse(review(plan,self.cert)["accepted"])
        plan=copy.deepcopy(self.plan);plan["eligible"].append(copy.deepcopy(plan["eligible"][0]))
        with self.assertRaises(ValueError):compile_plan(plan)
    def test_same_names_distinct_namespaces(self):
        p=dict(tasks=["source"],workers={"source":1},eligible=[dict(task="source",worker="source",cost=0)])
        graph,_,_=compile_plan(p)
        self.assertEqual(len(set(graph["nodes"])),4)
    def test_suboptimal_dual(self):
        self.cert["mincost"]["potentials"]["t:flex"]=-999
        self.assertFalse(review(self.plan,self.cert)["accepted"])
if __name__=="__main__":unittest.main()
