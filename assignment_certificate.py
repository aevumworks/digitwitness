"""Verify maximum-cardinality, then minimum-cost task-to-worker assignment."""
import argparse
import hashlib
import json
from pathlib import Path
import maxflow_certificate as mf
import mincost_certificate as mc


def compile_plan(plan):
    if type(plan) is not dict or set(plan)!={"tasks","workers","eligible"}:
        raise ValueError("explicit task, worker and eligibility rosters required")
    tasks = plan["tasks"]
    workers = plan["workers"]
    eligible = plan["eligible"]
    if (type(tasks) is not list or len(tasks)>1000 or any(type(t) is not str or not t for t in tasks)
        or len(set(tasks))!=len(tasks) or type(workers) is not dict or len(workers)>1000
        or any(type(w) is not str or not w or type(c) is not int or not 0<=c<=1000 for w,c in workers.items())
        or type(eligible) is not list or len(eligible)>12000):
        raise ValueError("invalid roster or budget")
    sources={t:"t:"+t for t in tasks}
    sinks={w:"w:"+w for w in workers}
    cost={}
    for r in eligible:
        if (type(r) is not dict or set(r)!={"task","worker","cost"}
            or type(r["task"]) is not str or type(r["worker"]) is not str
            or r["task"] not in sources or r["worker"] not in sinks
            or type(r["cost"]) is not int or abs(r["cost"])>=2**63):
            raise ValueError("invalid eligible edge")
        k=(r["task"],r["worker"])
        if k in cost:raise ValueError("duplicate eligible edge")
        cost[k]=r["cost"]
    edges=[dict(u="source",v=sources[t],capacity=1,cost=0) for t in tasks]
    edges.extend(dict(u=sources[t],v=sinks[w],capacity=1,cost=c) for (t,w),c in cost.items())
    edges.extend(dict(u=sinks[w],v="sink",capacity=c,cost=0) for w,c in workers.items())
    nodes=["source",*sources.values(),*sinks.values(),"sink"]
    maxplan=dict(nodes=nodes,source="source",sink="sink",
                 edges=[{k:v for k,v in e.items() if k!="cost"} for e in edges])
    return maxplan,edges,cost


def review(plan, certificate):
    maxplan,edges,cost=compile_plan(plan)
    if type(certificate) is not dict or set(certificate)!={"maxflow","mincost","assignment"}:
        raise ValueError("both certificates and delivered assignment required")
    highest=mf.review(maxplan,certificate["maxflow"])
    value=highest["value"]
    if value>len(plan["tasks"]):raise ValueError("invalid cardinality")
    demands=dict.fromkeys(maxplan["nodes"],0)
    demands["source"]=-value
    demands["sink"]=value
    cheapest=mc.review(dict(demands=demands,edges=edges),certificate["mincost"])
    flows={(r["u"],r["v"]):r["flow"] for r in certificate["mincost"]["flows"]}
    expected={t:w for t,w in cost if flows["t:"+t,"w:"+w]==1}
    actual=certificate["assignment"]
    if (type(actual) is not dict or any(type(t) is not str or type(w) is not str for t,w in actual.items())):
        raise ValueError("explicit assignment required")
    matches=expected==actual
    accepted=highest["accepted"] and cheapest["accepted"] and matches
    return dict(accepted=accepted,maximum_cardinality=value,minimum_cost=cheapest["cost"],
                assignment_matches=matches,maxflow=highest,mincost=cheapest,
                unassigned=[t for t in plan["tasks"] if t not in actual])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("certificate",type=Path)
    p.add_argument("--sha256",required=True);a=p.parse_args()
    def load(path,pin=None):
        with path.open("rb") as f:raw=f.read(4*1024*1024+1)
        if len(raw)>4*1024*1024 or (pin is not None and hashlib.sha256(raw).hexdigest()!=pin):
            raise ValueError("budget or plan pin")
        return json.loads(raw,object_pairs_hook=mf.unique)
    try:r=review(load(a.plan,a.sha256),load(a.certificate))
    except (ValueError,TypeError,KeyError,OSError):
        print(json.dumps({"accepted":False,"error":"invalid or unavailable evidence"}));return 2
    print(json.dumps(r));return int(not r["accepted"])
if __name__=="__main__":raise SystemExit(main())
