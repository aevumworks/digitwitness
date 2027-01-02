"""Native NetworkX five algorithms against independent enumerated cut oracle."""
import itertools,json,random
import networkx as nx
from maxflow_certificate import review

def graphs():
    def mk(n,edges):
        return dict(nodes=[str(i) for i in range(n)],source="0",sink=str(n-1),
                    edges=[dict(u=str(u),v=str(v),capacity=w) for u,v,w in sorted(edges)])
    yield mk(4,[(0,1,5),(1,2,3),(2,1,7),(2,3,4),(0,2,2),(1,3,2)])
    yield mk(4,[(0,1,0),(1,2,5),(3,2,1)])
    yield mk(4,[(0,1,2**53+1),(1,3,2**53+1),(0,2,2**53+3),(2,3,2**53+3)])
    for seed in range(9):
        rng=random.Random(seed);n=5+seed%3
        yield mk(n,[(u,v,rng.randrange(0,12)) for u in range(n) for v in range(n) if u!=v and rng.random()<0.35])

def enumerate_cut(p):
    interior=[n for n in p["nodes"] if n not in (p["source"],p["sink"])]
    best=None
    for bits in itertools.product((False,True),repeat=len(interior)):
        side={p["source"]}|{n for n,b in zip(interior,bits) if b}
        value=sum(e["capacity"] for e in p["edges"] if e["u"] in side and e["v"] not in side)
        if best is None or value<best:best=value
    return best

def run():
    records=[]
    funcs=[nx.algorithms.flow.edmonds_karp,nx.algorithms.flow.shortest_augmenting_path,
           nx.algorithms.flow.preflow_push,nx.algorithms.flow.dinitz,nx.algorithms.flow.boykov_kolmogorov]
    for i,p in enumerate(graphs()):
        g=nx.DiGraph();g.add_nodes_from(p["nodes"]);g.add_weighted_edges_from([(e["u"],e["v"],e["capacity"]) for e in p["edges"]],weight="capacity")
        expected=enumerate_cut(p)
        for func in funcs:
            value,flow=nx.maximum_flow(g,p["source"],p["sink"],flow_func=func)
            cut,(a,b)=nx.minimum_cut(g,p["source"],p["sink"],flow_func=func)
            assert value==cut==expected
            cert={"value":value,"source_side":sorted(a),"flows":[dict(u=e["u"],v=e["v"],flow=flow[e["u"]][e["v"]]) for e in p["edges"]]}
            report=review(p,cert);assert report["accepted"]
            records.append(dict(case=i,algorithm=func.__name__,oracle=expected,plan=p,certificate=cert,report=report))
    return dict(networkx=nx.__version__,observations=records)
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
