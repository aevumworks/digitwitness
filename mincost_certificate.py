"""Check exact feasible directed integer min-cost flow and residual dual potentials."""
import argparse,hashlib,json
from pathlib import Path
from maxflow_certificate import unique

def validate(plan):
    if type(plan) is not dict or set(plan)!={"demands","edges"} or type(plan["demands"]) is not dict:
        raise ValueError("explicit demand roster required")
    demands=plan["demands"]
    if (not 1<=len(demands)<=2048 or any(type(k) is not str or not k or type(v) is not int or abs(v)>=(1<<63) for k,v in demands.items())
        or sum(demands.values())!=0):
        raise ValueError("balanced signed integer demands required")
    if type(plan["edges"]) is not list or len(plan["edges"])>16384:raise ValueError("edge budget")
    edges={}
    for e in plan["edges"]:
        if (type(e) is not dict or set(e)!={"u","v","capacity","cost"} or type(e["u"]) is not str or type(e["v"]) is not str
            or e["u"] not in demands or e["v"] not in demands or e["u"]==e["v"]
            or type(e["capacity"]) is not int or not 0<=e["capacity"]<(1<<63)
            or type(e["cost"]) is not int or abs(e["cost"])>=(1<<63)):
            raise ValueError("invalid directed edge")
        k=(e["u"],e["v"])
        if k in edges:raise ValueError("duplicate edge")
        edges[k]=(e["capacity"],e["cost"])
    return demands,edges

def flow_records(rows,edges):
    if type(rows) is not list:raise ValueError("flow roster required")
    result={}
    for r in rows:
        if type(r) is not dict or set(r)!={"u","v","flow"} or type(r["u"]) is not str or type(r["v"]) is not str or type(r["flow"]) is not int:
            raise ValueError("invalid flow")
        k=(r["u"],r["v"])
        if k in result:raise ValueError("duplicate flow")
        result[k]=r["flow"]
    if set(result)!=set(edges):raise ValueError("complete flow roster required")
    return result

def residual(edges,flow):
    for (u,v),(cap,cost) in edges.items():
        f=flow[u,v]
        if f<cap:yield (u,v,cost)
        if f>0:yield (v,u,-cost)

def feasible(demands,edges,flow):
    balance=dict.fromkeys(demands,0);violations=[]
    for (u,v),f in flow.items():
        cap,_=edges[u,v]
        if not 0<=f<=cap:violations.append([u,v])
        balance[u]-=f;balance[v]+=f
    imbalanced=[n for n in demands if demands[n]!=balance[n]]
    return violations,imbalanced

def derive(plan,rows):
    """Derive a potential from a feasible solution; reject a negative residual cycle."""
    d,e=validate(plan);f=flow_records(rows,e)
    if any(feasible(d,e,f)):raise ValueError("infeasible supplied flow")
    arcs=list(residual(e,f));p=dict.fromkeys(d,0)
    for _ in range(len(d)):
        changed=False
        for u,v,c in arcs:
            if p[v]>p[u]+c:p[v]=p[u]+c;changed=True
        if not changed:break
    else:raise ValueError("negative cost residual cycle")
    return p

def review(plan,cert):
    demands,edges=validate(plan)
    if type(cert) is not dict or set(cert)!={"cost","flows","potentials"} or type(cert["cost"]) is not int:
        raise ValueError("invalid certificate")
    f=flow_records(cert["flows"],edges);p=cert["potentials"]
    if type(p) is not dict or set(p)!=set(demands) or any(type(v) is not int for v in p.values()):
        raise ValueError("complete integer potentials required")
    violations,imbalanced=feasible(demands,edges,f)
    cost=sum(e[1]*f[k] for k,e in edges.items())
    negative=[]
    if not violations:
        for u,v,c in residual(edges,f):
            r=c+p[u]-p[v]
            if r<0:negative.append(dict(u=u,v=v,residual_cost=c,reduced_cost=r))
    return dict(accepted=not violations and not imbalanced and not negative and cost==cert["cost"],
                cost=cost,declared_cost=cert["cost"],cost_matches=cost==cert["cost"],capacity_violations=violations,imbalanced_nodes=imbalanced,negative_reduced_arcs=negative)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("certificate",type=Path);p.add_argument("--sha256",required=True);a=p.parse_args()
    def load(path,pin=None):
        with path.open("rb") as f:raw=f.read(4*1024*1024+1)
        if len(raw)>4*1024*1024 or (pin is not None and hashlib.sha256(raw).hexdigest()!=pin):raise ValueError("budget or approved pin")
        return json.loads(raw,object_pairs_hook=unique)
    try:r=review(load(a.plan,a.sha256),load(a.certificate))
    except (OSError,ValueError,TypeError,KeyError):
        print(json.dumps({"accepted":False,"error":"invalid or unavailable evidence"}));return 2
    print(json.dumps(r));return int(not r["accepted"])
if __name__=="__main__":raise SystemExit(main())
