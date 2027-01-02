"""Compare the dependency-free producer with the native solvers and independent enumerator."""
import json,random
import networkx as nx
from assignment_native import cases,oracle,solve as native
from assignment_solver import solve
from assignment_certificate import review

def run():
    rows=[]
    for i,p in enumerate(cases()):
        actual=review(p,solve(p));expected=oracle(p)
        assert actual["accepted"] and [actual["maximum_cardinality"],actual["minimum_cost"]]==expected
        other=review(p,native(p))
        assert other["accepted"] and [other["maximum_cardinality"],other["minimum_cost"]]==expected
        rows.append(dict(case=i,objective=expected,accepted=True))
    for seed in range(6):
        rng=random.Random(seed)
        tasks=[f"task{n}" for n in range(128)]
        workers={f"worker{n}":rng.randrange(1,4) for n in range(64)}
        p=dict(tasks=tasks,workers=workers,eligible=[dict(task=t,worker=w,cost=rng.randrange(-50,51)) for t in tasks for w in workers if rng.random()<.25])
        actual=review(p,solve(p));other=review(p,native(p))
        assert actual["accepted"] and other["accepted"]
        score=[actual["maximum_cardinality"],actual["minimum_cost"]]
        assert score==[other["maximum_cardinality"],other["minimum_cost"]]
        rows.append(dict(case=52+seed,objective=score,edges=len(p["eligible"]),accepted=True))
    return dict(networkx=nx.__version__,observations=rows)
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
