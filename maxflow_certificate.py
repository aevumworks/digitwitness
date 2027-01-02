"""Verify a directed integer max-flow using independent feasible-flow/min-cut certificates."""
import argparse,hashlib,json
from pathlib import Path


def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate JSON key")
        out[k]=v
    return out


def validate(plan):
    if type(plan) is not dict or set(plan)!={"nodes","edges","source","sink"} or type(plan["nodes"]) is not list:
        raise ValueError("explicit directed graph required")
    nodes=plan["nodes"]
    if (not 2<=len(nodes)<=2048 or any(type(x) is not str or not x for x in nodes)
        or len(set(nodes))!=len(nodes)):
        raise ValueError("unique string node roster required")
    node_set=set(nodes)
    s,t=plan["source"],plan["sink"]
    if type(s) is not str or type(t) is not str or s==t or s not in node_set or t not in node_set:
        raise ValueError("distinct terminals required")
    if type(plan["edges"]) is not list or len(plan["edges"])>16384:raise ValueError("edge budget")
    cap={}
    for e in plan["edges"]:
        if (type(e) is not dict or set(e)!={"u","v","capacity"} or type(e["u"]) is not str or type(e["v"]) is not str
            or e["u"]==e["v"] or e["u"] not in node_set or e["v"] not in node_set
            or type(e["capacity"]) is not int or not 0<=e["capacity"]<(1<<63)):
            raise ValueError("invalid directed capacity")
        k=(e["u"],e["v"])
        if k in cap:raise ValueError("duplicate directed edge")
        cap[k]=e["capacity"]
    return nodes,s,t,cap


def review(plan,cert):
    nodes,s,t,cap=validate(plan)
    if (type(cert) is not dict or set(cert)!={"value","flows","source_side"}
        or type(cert["value"]) is not int or cert["value"]<0
        or type(cert["flows"]) is not list or type(cert["source_side"]) is not list):
        raise ValueError("invalid certificate")
    flows={}
    for e in cert["flows"]:
        if type(e) is not dict or set(e)!={"u","v","flow"} or type(e["u"]) is not str or type(e["v"]) is not str or type(e["flow"]) is not int:
            raise ValueError("invalid flow record")
        k=(e["u"],e["v"])
        if k in flows:raise ValueError("duplicate flow record")
        flows[k]=e["flow"]
    if set(cap)!=set(flows):raise ValueError("complete edge flow roster required")
    side=cert["source_side"]
    if any(type(x) is not str for x in side) or len(set(side))!=len(side) or not set(side)<=set(nodes) or s not in side or t in side:
        raise ValueError("invalid source-side cut")
    side=set(side)
    balance={n:0 for n in nodes}
    violated=[]
    for (u,v),f in flows.items():
        if not 0<=f<=cap[(u,v)]:violated.append([u,v])
        balance[u]+=f;balance[v]-=f
    value=cert["value"]
    imbalance=[n for n in nodes if balance[n]!=(value if n==s else -value if n==t else 0)]
    cut=sum(c for (u,v),c in cap.items() if u in side and v not in side)
    return dict(accepted=not violated and not imbalance and value==cut,capacity_violations=violated,
                imbalanced_nodes=imbalance,value=value,cut_capacity=cut)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("certificate",type=Path);p.add_argument("--sha256",required=True);a=p.parse_args()
    def load(path,pin=None):
        with path.open("rb") as f:raw=f.read(4*1024*1024+1)
        if len(raw)>4*1024*1024 or (pin is not None and hashlib.sha256(raw).hexdigest()!=pin):raise ValueError("input budget or plan pin")
        return json.loads(raw,object_pairs_hook=unique)
    try:r=review(load(a.plan,a.sha256),load(a.certificate))
    except (ValueError,TypeError,KeyError,OSError):
        print(json.dumps({"accepted":False,"error":"invalid or unavailable evidence"}));return 2
    print(json.dumps(r));return int(not r["accepted"])
if __name__=="__main__":raise SystemExit(main())
