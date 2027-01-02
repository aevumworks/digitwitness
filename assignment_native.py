"""Real NetworkX allocation versus exhaustive independent roster enumeration."""
import itertools,json,random
import networkx as nx
from assignment_certificate import compile_plan,review
from mincost_certificate import derive


def cases():
    yield dict(tasks=["flex","special","overflow"],workers={"A":1,"B":1},
               eligible=[dict(task=t,worker=w,cost=c) for t,w,c in
                         [("flex","A",0),("flex","B",3),("special","A",1)]])
    yield dict(tasks=["t:A","A"],workers={"A":1,"t:A":1},eligible=[
        dict(task="t:A",worker="A",cost=2**53+1),dict(task="t:A",worker="t:A",cost=2**53+2),
        dict(task="A",worker="A",cost=0),dict(task="A",worker="t:A",cost=2)])
    yield dict(tasks=["lonely"],workers={"zero":0},eligible=[dict(task="lonely",worker="zero",cost=-1)])
    yield dict(tasks=[],workers={},eligible=[])
    for seed in range(48):
        rng=random.Random(seed)
        ts=[str(i) for i in range(rng.randrange(1,7))]
        ws={str(i):rng.randrange(3) for i in range(rng.randrange(1,5))}
        yield dict(tasks=ts,workers=ws,eligible=[dict(task=t,worker=w,cost=rng.randrange(-10,11))
                   for t in ts for w in ws if rng.random()<.6])


def oracle(plan):
    price={(r["task"],r["worker"]):r["cost"] for r in plan["eligible"]}
    choices=[[None]+[w for w in plan["workers"] if (t,w) in price] for t in plan["tasks"]]
    best=None
    for seq in itertools.product(*choices):
        if any(seq.count(w)>cap for w,cap in plan["workers"].items()):continue
        score=(-sum(w is not None for w in seq),sum(price[t,w] for t,w in zip(plan["tasks"],seq) if w is not None))
        if best is None or score<best:best=score
    return [-best[0],best[1]]


def solve(plan,algorithm=nx.network_simplex):
    mp,edges,cost=compile_plan(plan)
    g=nx.DiGraph();g.add_nodes_from(mp["nodes"])
    g.add_edges_from((e["u"],e["v"],{"capacity":e["capacity"],"weight":e["cost"]}) for e in edges)
    value,flow=nx.maximum_flow(g,"source","sink")
    cut,(left,_)=nx.minimum_cut(g,"source","sink")
    assert cut==value
    def records(f):return [dict(u=e["u"],v=e["v"],flow=f[e["u"]][e["v"]]) for e in edges]
    maxcert=dict(value=value,flows=records(flow),source_side=sorted(left))
    demands=dict.fromkeys(g,0);demands.update(source=-value,sink=value)
    nx.set_node_attributes(g,demands,"demand")
    c,f=algorithm(g);rows=records(f)
    result=dict(maxflow=maxcert,mincost=dict(cost=c,flows=rows,potentials=derive(dict(demands=demands,edges=edges),rows)),
                assignment={t:w for t,w in cost if f["t:"+t]["w:"+w]==1})
    return result


def run():
    results=[]
    for i,p in enumerate(cases()):
        expected=oracle(p)
        for algo in (nx.network_simplex,nx.capacity_scaling):
            cert=solve(p,algo);r=review(p,cert)
            assert r["accepted"] and [r["maximum_cardinality"],r["minimum_cost"]]==expected
            results.append(dict(case=i,algorithm=algo.__name__,objective=expected,unassigned=len(r["unassigned"]),accepted=True))
    return dict(networkx=nx.__version__,observations=results)
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
