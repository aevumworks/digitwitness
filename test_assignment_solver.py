import itertools
import json
import random
import unittest
from pathlib import Path
from assignment_solver import solve
from assignment_certificate import review

class SolverTests(unittest.TestCase):
    def test_random_exhaustive(self):
        for seed in range(250):
            r=random.Random(seed);tasks=[str(i) for i in range(r.randrange(1,6))]
            workers={str(i):r.randrange(0,3) for i in range(r.randrange(1,5))}
            costs={(t,w):r.randrange(-12,13) for t in tasks for w in workers if r.random()<.6}
            p=dict(tasks=tasks,workers=workers,eligible=[dict(task=t,worker=w,cost=c) for (t,w),c in costs.items()])
            best=min((-sum(w is not None for w in seq),sum(costs[t,w] for t,w in zip(tasks,seq) if w is not None))
                for seq in itertools.product(*([None]+[w for w in workers if (t,w) in costs] for t in tasks))
                if all(seq.count(w)<=c for w,c in workers.items()))
            cert=solve(p);report=review(p,cert)
            self.assertTrue(report["accepted"]);self.assertEqual((-report["maximum_cardinality"],report["minimum_cost"]),best)
    def test_reassign(self):
        p=json.loads((Path(__file__).parent/"assignment-demo/plan.json").read_text())
        cert=solve(p)
        self.assertEqual(cert["assignment"],{"flex":"B","special":"A"})
    def test_empty(self):
        self.assertTrue(review(dict(tasks=[],workers={},eligible=[]),solve(dict(tasks=[],workers={},eligible=[])))["accepted"])
    def test_large_integers(self):
        p=dict(tasks=["x"],workers={"a":1,"b":1},eligible=[dict(task="x",worker="a",cost=2**53+2),dict(task="x",worker="b",cost=2**53+1)])
        self.assertEqual(solve(p)["assignment"],{"x":"b"})
    def test_bound(self):
        with self.assertRaises(ValueError):solve(dict(tasks=[str(i) for i in range(129)],workers={},eligible=[]))
if __name__=="__main__":unittest.main()
