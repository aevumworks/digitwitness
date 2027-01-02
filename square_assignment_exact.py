"""Exact integer centering and independently checkable full square assignment receipt."""
import argparse,hashlib,json
from pathlib import Path
from maxflow_certificate import unique
from mincost_certificate import derive,review as minreview

def matrix(plan):
    if type(plan) is not dict or set(plan)!={"rows","columns","costs"}:raise ValueError("explicit square plan")
    rows,cols,costs=plan["rows"],plan["columns"],plan["costs"]
    if type(rows) is not list or type(cols) is not list or not 1<=len(rows)==len(cols)<=64:
        raise ValueError("square complete assignment only")
    for names in (rows,cols):
        if any(type(x) is not str or not x for x in names) or len(set(names))!=len(names):raise ValueError("unique labels")
    if (type(costs) is not list or len(costs)!=len(rows)
        or any(type(r) is not list or len(r)!=len(cols)
               or any(type(x) is not int or abs(x)>=2**63 for x in r) for r in costs)):
        raise ValueError("signed integer matrix required")
    return rows,cols,costs

def center(plan):
    """Subtract exact row and column offsets before any floating conversion."""
    rows,cols,a=matrix(plan)
    rowmin=[min(r) for r in a]
    b=[[x-m for x in r] for r,m in zip(a,rowmin)]
    colmin=[min(r[j] for r in b) for j in range(len(cols))]
    c=[[x-colmin[j] for j,x in enumerate(r)] for r in b]
    # Conservative operating bound; still verify integer optimality independently.
    if len(rows)*max(map(max,c))>2**40:raise ValueError("centered dynamic range exceeds operating bound")
    return dict(costs=c,offset=sum(rowmin)+sum(colmin))

def graph(plan):
    rows,cols,a=matrix(plan);d={**{"r:"+r:-1 for r in rows},**{"c:"+c:1 for c in cols}}
    edges=[dict(u="r:"+r,v="c:"+c,capacity=1,cost=a[i][j]) for i,r in enumerate(rows) for j,c in enumerate(cols)]
    return dict(demands=d,edges=edges)

def candidate(plan,pairs):
    rows,cols,a=matrix(plan)
    if (type(pairs) is not dict or set(pairs)!=set(rows) or any(type(v) is not str for v in pairs.values())
        or set(pairs.values())!=set(cols)):raise ValueError("complete bijection required")
    g=graph(plan)
    flows=[dict(u=e["u"],v=e["v"],flow=int("c:"+pairs[e["u"][2:]]==e["v"])) for e in g["edges"]]
    cost=sum(e["cost"]*f["flow"] for e,f in zip(g["edges"],flows))
    return g,flows,cost

def certify(plan,pairs):
    g,flows,cost=candidate(plan,pairs)
    return dict(pairs=pairs,cost=cost,potentials=derive(g,flows))

def review(plan,cert):
    if type(cert) is not dict or set(cert)!={"pairs","cost","potentials"}:raise ValueError("candidate certificate")
    g,flows,cost=candidate(plan,cert["pairs"])
    r=minreview(g,dict(cost=cert["cost"],flows=flows,potentials=cert["potentials"]))
    return dict(accepted=r["accepted"],exact_cost=cost,negative_reduced_arcs=r["negative_reduced_arcs"],cost_matches=r["cost_matches"])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("certificate",type=Path);p.add_argument("--sha256",required=True);a=p.parse_args()
    def load(path,pin=None):
        with path.open("rb") as f:b=f.read(4*1024*1024+1)
        if len(b)>4*1024*1024 or (pin is not None and hashlib.sha256(b).hexdigest()!=pin):raise ValueError("budget or pin")
        return json.loads(b,object_pairs_hook=unique)
    try:r=review(load(a.plan,a.sha256),load(a.certificate))
    except (ValueError,TypeError,KeyError,OSError):
        print(json.dumps({"accepted":False,"error":"invalid or unavailable evidence"}));return 2
    print(json.dumps(r));return int(not r["accepted"])
if __name__=="__main__":raise SystemExit(main())
