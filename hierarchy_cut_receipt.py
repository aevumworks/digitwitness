"""Review a binary agglomerative tree against a strict subtree-distance cut."""
import argparse
import json
from decimal import Decimal
from pathlib import Path

def number(v):
    if isinstance(v,bool) or not isinstance(v,(str,int,float,Decimal)):
        raise ValueError("distance must be numeric")
    try: d=Decimal(str(v))
    except ArithmeticError as e: raise ValueError("invalid distance") from e
    if not d.is_finite() or d<0: raise ValueError("nonnegative finite distance required")
    return d

def partition(n,children,distances,threshold):
    if type(n) is not int or not 1<=n<=4096: raise ValueError("leaf count must be 1..4096")
    if not isinstance(children,list) or not isinstance(distances,list) or len(children)!=n-1 or len(distances)!=n-1:
        raise ValueError("complete binary merge roster required")
    limit=number(threshold)
    # Each child may appear only once; chronological ordering makes cycles impossible.
    used=set(); max_distance=[Decimal(0)]*n; below=[True]*n
    for i,(pair,d) in enumerate(zip(children,distances),start=n):
        if not isinstance(pair,list) or len(pair)!=2 or any(type(c) is not int or not 0<=c<i for c in pair) or pair[0]==pair[1] or any(c in used for c in pair):
            raise ValueError("invalid merge child roster")
        a,b=pair; used.update(pair)
        maximum=max(number(d),max_distance[a],max_distance[b])
        max_distance.append(maximum);below.append(maximum<limit)
    if len(used)!=2*n-2: raise ValueError("invalid tree")
    # Descend only when a merge or one of its descendants violates the limit.
    roots=[]; pending=[2*n-2]
    while pending:
        node=pending.pop()
        if node<n or below[node]: roots.append(node)
        else: pending.extend(children[node-n])
    groups=[]
    for root in roots:
        leaves=[];pending=[root]
        while pending:
            node=pending.pop()
            if node<n: leaves.append(node)
            else: pending.extend(children[node-n])
        groups.append(sorted(leaves))
    return sorted(groups)

def review(n,children,distances,threshold,labels):
    expected=partition(n,children,distances,threshold)
    if not isinstance(labels,list) or len(labels)!=n or any(type(k) is not int for k in labels):
        raise ValueError("one integer cluster label per leaf required")
    grouped={}
    for i,k in enumerate(labels): grouped.setdefault(k,[]).append(i)
    observed=sorted(grouped.values())
    return {"matches":expected==observed,"expected_clusters":expected,"observed_clusters":observed,
            "expected_count":len(expected),"observed_count":len(observed)}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("input",type=Path);a=p.parse_args()
    try:
        data=json.loads(a.input.read_text(encoding="utf-8"),parse_float=Decimal)
        if not isinstance(data,dict):raise ValueError("object required")
        result=review(**data);print(json.dumps(result,indent=2));return int(not result["matches"])
    except (ValueError,TypeError,KeyError,OSError) as e:
        print(json.dumps({"error":str(e)}));return 2
if __name__=="__main__":raise SystemExit(main())
