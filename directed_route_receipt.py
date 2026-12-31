"""Verify the actual route, reported cost, and independent optimum separately."""
import argparse
import hashlib
import json
from pathlib import Path
from shortest_path_receipt import distances


def review(graph, source, target, path, reported, *, optimum=None):
    n=len(graph)
    if type(source) is not int or type(target) is not int or not (0<=source<n and 0<=target<n):
        raise ValueError("approved endpoints required")
    best=distances(graph)[source][target] if optimum is None else optimum[source][target]
    if reported is not None and (type(reported) is not int or reported<0):
        raise ValueError("reported cost must be nonnegative integer or null")
    actual=None
    valid=False
    if path is None:
        valid=best is None
    elif isinstance(path,list) and 0<len(path)<=n and all(type(i) is int and 0<=i<n for i in path):
        valid=path[0]==source and path[-1]==target and len(set(path))==len(path)
        if valid:
            edges=[graph[a][b] for a,b in zip(path,path[1:])]
            valid=all(w>0 for w in edges)
            if valid:actual=sum(edges)
    return {"match":valid and reported==actual==best,"valid_route":valid,
            "actual_cost":actual,"reported_cost":reported,"optimal_cost":best,
            "cost_matches_route":valid and reported==actual,"route_optimal":valid and actual==best}


def review_many(plan, delivered):
    """One independent graph calculation for a pinned ordered query roster."""
    if not isinstance(plan,dict) or set(plan)!={"graph","queries"}:
        raise ValueError("batch approval fields")
    graph=plan["graph"];optimum=distances(graph)
    queries=plan["queries"]
    if not isinstance(queries,list) or not 1<=len(queries)<=10000:
        raise ValueError("bounded approved query roster")
    roster={}
    for query in queries:
        if not isinstance(query,dict) or set(query)!={"id","source","target"}:
            raise ValueError("query fields")
        key=query["id"]
        if not isinstance(key,str) or not 1<=len(key)<=256 or key in roster:
            raise ValueError("unique approved query ID")
        for endpoint in ("source","target"):
            value=query[endpoint]
            if type(value) is not int or not 0<=value<len(graph):raise ValueError("approved endpoints")
        roster[key]=query
    if not isinstance(delivered,list) or len(delivered)>20000:
        raise ValueError("bounded delivered roster")
    received={};duplicates=set()
    for row in delivered:
        if not isinstance(row,dict) or set(row)!={"id","path","cost"} or not isinstance(row["id"],str) or not 1<=len(row["id"])<=256:
            raise ValueError("delivered row fields")
        key=row["id"]
        if key in received:duplicates.add(key)
        else:received[key]=row
    missing=[k for k in roster if k not in received]
    extra=sorted(received.keys()-roster.keys())
    rows=[]
    for key,q in roster.items():
        if key not in received or key in duplicates:continue
        delivery=received[key]
        rows.append({"id":key,**review(graph,q["source"],q["target"],delivery["path"],delivery["cost"],optimum=optimum)})
    return {"match":not (missing or extra or duplicates) and all(row["match"] for row in rows),
            "missing":missing,"extra":extra,"duplicates":sorted(duplicates),
            "checked":len(rows),"rows":rows}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--require-plan-sha256",required=True)
    p.add_argument("--batch",action="store_true");a=p.parse_args()
    try:
        with a.plan.open("rb") as f: raw=f.read(4*1024*1024+1)
        if len(raw)>4*1024*1024 or hashlib.sha256(raw).hexdigest()!=a.require_plan_sha256:raise ValueError("plan pin")
        plan=json.loads(raw)
        limit=16*1024*1024 if a.batch else 65536
        with a.output.open("rb") as f: output=f.read(limit+1)
        if len(output)>limit:raise ValueError("output budget")
        result=json.loads(output)
        if a.batch:r=review_many(plan,result)
        else:
            if set(plan)!={"graph","source","target"} or set(result)!={"path","cost"}:raise ValueError("fields")
            r=review(plan["graph"],plan["source"],plan["target"],result["path"],result["cost"])
    except (OSError,ValueError,TypeError,KeyError):
        p.exit(2,"route evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["match"])
if __name__=="__main__":raise SystemExit(main())
