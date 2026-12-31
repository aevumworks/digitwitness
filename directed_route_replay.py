"""Run real NetworkX callback vs attribute queries on synthetic directed graphs."""
import json,random
from shortest_path_receipt import distances
from directed_route_receipt import review

def graphs():
    yield [[0,1,3],[1,0,1],[1,1,0]]
    for seed in range(1,8):
        r=random.Random(seed);n=3+seed%3
        yield [[0 if a==b else r.randrange(1,10) for b in range(n)] for a in range(n)]

def replay():
    import networkx as nx
    rows=[]
    for index,graph in enumerate(graphs()):
        n=len(graph);g=nx.DiGraph()
        g.add_nodes_from(range(n))
        for a in range(n):
            for b in range(n):
                if graph[a][b]:g.add_edge(a,b,cost=graph[a][b])
        def callback(a,b,data):return graph[a][b]
        optimum=distances(graph)
        for target in range(n):
            target_paths=nx.shortest_path(g,target=target,weight=callback)
            target_costs=nx.shortest_path_length(g,target=target,weight=callback)
            attr_paths=nx.shortest_path(g,target=target,weight="cost")
            attr_costs=nx.shortest_path_length(g,target=target,weight="cost")
            for source in range(n):
                if source==target:continue
                cases=(("explicit_callback",nx.shortest_path(g,source,target,weight=callback),nx.shortest_path_length(g,source,target,weight=callback)),
                       ("target_callback",target_paths[source],target_costs[source]),
                       ("target_attribute",attr_paths[source],attr_costs[source]))
                for method,path,cost in cases:
                    r=review(graph,source,target,path,cost,optimum=optimum)
                    if method!="target_callback":assert r["match"]
                    rows.append({"graph_id":index,"source":source,"target":target,"method":method,"path":path,"cost":cost})
    return {"networkx":nx.__version__,"graphs":list(graphs()),"cases":rows}

if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,separators=(",",":")))
