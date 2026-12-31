"""Review exact integer insertion indices independently of chunk partitioning."""
import argparse
from bisect import bisect_left,bisect_right
import hashlib
import json
from pathlib import Path
from scalar_table_search import read

MAX_ITEMS=100000


def token(x):
    if x is None:return None
    if type(x) is not int or not -(2**63)<=x<2**63:
        raise ValueError("exact signed integer or null required")
    return x


def expected(plan):
    if type(plan) is not dict or set(plan)!={"chunks","needles","side","null_placement"}:
        raise ValueError("explicit insertion contract")
    chunks,needles,side,placement=(plan[k] for k in ("chunks","needles","side","null_placement"))
    if (type(chunks) is not list or not 1<=len(chunks)<=4096 or type(needles) is not list
            or not 1<=len(needles)<=MAX_ITEMS or side not in ("left","right") or placement not in ("start","end")):
        raise ValueError("bounded chunk/search policy")
    # Build only the non-null sorted window; check order and null
    # placement while consuming the approved physical chunk roster.
    nonnull=[];total=0;nulls=0;seen_null=False
    for chunk in chunks:
        if type(chunk) is not list or len(chunk)>MAX_ITEMS-total:
            raise ValueError("bounded chunk")
        total+=len(chunk)
        for item in chunk:
            value=token(item)
            if value is None:
                if placement=="start" and nonnull:
                    raise ValueError("nulls must occupy the declared end")
                nulls+=1
                seen_null=True
                continue
            if placement=="end" and seen_null:
                raise ValueError("nulls must occupy the declared end")
            if nonnull and value<nonnull[-1]:
                raise ValueError("sorted nonempty non-null values required")
            nonnull.append(value)
    if not nonnull:
        raise ValueError("sorted nonempty non-null values required")
    offset=nulls if placement=="start" else 0
    fn=bisect_left if side=="left" else bisect_right
    return [None if token(x) is None else offset+fn(nonnull,x) for x in needles],total,offset,len(nonnull)


def review(plan,observed):
    want,total,offset,count=expected(plan)
    if type(observed) is not list or len(observed)>MAX_ITEMS:
        raise ValueError("bounded observed positions")
    if any(x is not None and (type(x) is not int or not 0<=x<=total) for x in observed):
        raise ValueError("literal insertion positions")
    changed=[i for i,(a,b) in enumerate(zip(want,observed)) if a!=b]
    null_mismatch=[i for i in changed if (want[i] is None)!=(observed[i] is None)]
    beyond_non_null=[i for i,x in enumerate(observed) if x is not None and not offset<=x<=offset+count]
    return {"matched":want==observed,"expected_positions":want,"observed_positions":observed,
            "changed_needle_indices":changed,"null_mismatch_indices":null_mismatch,
            "outside_non_null_window_indices":beyond_non_null,"missing_positions":max(0,len(want)-len(observed)),
            "extra_positions":max(0,len(observed)-len(want))}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:
            raise ValueError("approved plan pin")
        _,observed=read(a.observed);r=review(plan,observed)
    except (ValueError,TypeError,OSError,RecursionError,OverflowError):
        p.exit(2,"insertion evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
