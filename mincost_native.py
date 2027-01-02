"""Two actual NetworkX mincost algorithms versus exhaustive feasible flow oracle."""
import itertools,json,random
import networkx as nx
from mincost_certificate import derive,review

def graphs():
    def mk(d,edges):
        return dict(demands={str(i):x for i,x in enumerate(d)},
                    edges=[dict(u=str(u),v=str(v),capacity=cap,cost=c) for u,v,cap,c in sorted(edges)])
    yield mk([-2,0,0,2],[(0,1,2,1),(1,3,2,3),(0,2,2,2),(2,3,2,1),(1,2,1,-2)])
    yield mk([0,0,0],[(0,1,2,-3),(1,2,2,1),(2,0,2,1),(1,0,1,5)])
    yield mk([-1,0,1],[(0,1,1,2**53+1),(1,2,1,1),(0,2,1,2**53+5)])
    for seed in range(9):
        rng=random.Random(seed);n=4
        pairs=[(0,1),(1,3),(0,2),(2,3),(1,2),(2,1)]
        edges=[(u,v,rng.randrange(1,3),rng.randrange(-4,6)) for u,v in pairs]
        yield mk([-1,0,0,1],edges)

def oracle(plan):
    edges=plan["edges"];winner=None
    for flows in itertools.product(*(range(e["capacity"]+1) for e in edges)):
        balance=dict.fromkeys(plan["demands"],0);cost=0
        for e,f in zip(edges,flows):
            balance[e["u"]]-=f;balance[e["v"]]+=f;cost+=e["cost"]*f
        if balance==plan["demands"] and (winner is None or cost<winner):winner=cost
    if winner is None:raise AssertionError("fixture infeasible")
    return winner

def run():
    rows=[]
    for i,p in enumerate(graphs()):
        expected=oracle(p)
        g=nx.DiGraph();g.add_nodes_from((k,{"demand":v}) for k,v in p["demands"].items())
        g.add_edges_from((e["u"],e["v"],{"capacity":e["capacity"],"weight":e["cost"]}) for e in p["edges"])
        for func in (nx.network_simplex,nx.capacity_scaling):
            cost,flow=func(g)
            assert cost==expected
            records=[dict(u=e["u"],v=e["v"],flow=flow[e["u"]][e["v"]]) for e in p["edges"]]
            cert=dict(cost=cost,flows=records,potentials=derive(p,records))
            report=review(p,cert);assert report["accepted"]
            rows.append(dict(case=i,algorithm=func.__name__,oracle=expected,plan=p,certificate=cert,report=report))
    return dict(networkx=nx.__version__,observations=rows)
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
