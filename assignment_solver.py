"""Small dependency-free exact assignment producer with separately checkable certificates."""
import argparse
import hashlib
import json
from pathlib import Path
from collections import deque
from assignment_certificate import compile_plan, review
from maxflow_certificate import unique
from mincost_certificate import derive


def solve(plan):
    maxplan,edges,cost=compile_plan(plan)
    if len(plan["tasks"])>128 or len(plan["workers"])>64 or len(cost)>4096:
        raise ValueError("producer budget: 128 tasks, 64 workers, 4096 eligible edges")
    nodes=maxplan["nodes"]
    # Separate residual arcs, including reverse arcs, indexed by original edge.
    flow=[0]*len(edges)
    def residual():
        for i,e in enumerate(edges):
            if flow[i]<e["capacity"]:yield e["u"],e["v"],e["cost"],i,1
            if flow[i]>0:yield e["v"],e["u"],-e["cost"],i,-1

    cardinality=0
    while True:
        arcs=list(residual())
        distances={"source":0};parent={}
        for _ in range(len(nodes)-1):
            changed=False
            for u,v,c,i,d in arcs:
                if u in distances and (v not in distances or distances[v]>distances[u]+c):
                    distances[v]=distances[u]+c;parent[v]=(u,i,d);changed=True
            if not changed:break
        if any(u in distances and (v not in distances or distances[v]>distances[u]+c) for u,v,c,_,_ in arcs):
            raise RuntimeError("unexpected negative residual cycle")
        if "sink" not in distances:break
        # Every source-task arc has unit capacity, so augment by one.
        v="sink";visited=set()
        while v!="source":
            if v in visited or v not in parent:raise RuntimeError("invalid predecessor chain")
            visited.add(v);u,i,d=parent[v];flow[i]+=d;v=u
        cardinality+=1

    adjacency={n:[] for n in nodes}
    for u,v,_,_,_ in residual():adjacency[u].append(v)
    side={"source"};queue=deque(side)
    while queue:
        for v in adjacency[queue.popleft()]:
            if v not in side:side.add(v);queue.append(v)
    flows=[dict(u=e["u"],v=e["v"],flow=f) for e,f in zip(edges,flow)]
    demands=dict.fromkeys(nodes,0);demands.update(source=-cardinality,sink=cardinality)
    values={(r["u"],r["v"]):r["flow"] for r in flows}
    cert=dict(maxflow=dict(value=cardinality,flows=flows,source_side=sorted(side)),
              mincost=dict(cost=sum(e["cost"]*f for e,f in zip(edges,flow)),flows=flows,
                           potentials=derive(dict(demands=demands,edges=edges),flows)),
              assignment={t:w for t,w in cost if values["t:"+t,"w:"+w]==1})
    if not review(plan,cert)["accepted"]:raise RuntimeError("internal certificate failed")
    return cert


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("--sha256",required=True);a=p.parse_args()
    try:
        with a.plan.open("rb") as f:raw=f.read(4*1024*1024+1)
        if len(raw)>4*1024*1024 or hashlib.sha256(raw).hexdigest()!=a.sha256:raise ValueError("budget or pin")
        cert=solve(json.loads(raw,object_pairs_hook=unique))
    except (ValueError,TypeError,KeyError,OSError):
        print(json.dumps({"error":"invalid or unavailable plan"}));return 2
    print(json.dumps(cert,ensure_ascii=True,sort_keys=True,separators=(",",":")));return 0
if __name__=="__main__":raise SystemExit(main())
