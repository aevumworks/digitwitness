"""Verify logical selection order and full post-write identity independently."""
import argparse,hashlib,json
from pathlib import Path
from scalar_table_search import read

MAX_ROWS=100000

def ints(values):
    if type(values) is not list or len(values)>MAX_ROWS or any(
            type(v) is not int or not -(2**63)<=v<2**63 for v in values):
        raise ValueError("bounded exact signed integers")
    return values

def schedule(plan):
    if type(plan) is not dict or set(plan)!={"source","indices","replacement"}:
        raise ValueError("explicit original, ordered selection and values")
    src,idx,repl=(ints(plan[k]) for k in ("source","indices","replacement"))
    if (not idx or len(idx)!=len(repl) or len(set(idx))!=len(idx)
            or any(not 0<=i<len(src) for i in idx)):
        raise ValueError("distinct in-range nonempty selection")
    perm=sorted(range(len(idx)),key=idx.__getitem__)
    inverse=[0]*len(idx)
    for j,i in enumerate(perm):inverse[i]=j
    return {"sorted_indices":[idx[i] for i in perm],
            "sorted_replacement":[repl[i] for i in perm],"restore_order":inverse}

def expected(plan):
    schedule(plan)
    src=plan["source"];idx=plan["indices"]
    after=src.copy()
    for i,v in zip(idx,plan["replacement"]):after[i]=v
    return {"read":[src[i] for i in idx],"after":after}

def review(plan,observed):
    if type(observed) is not dict or set(observed)!={"read","after"}:
        raise ValueError("explicit read and complete resulting vector")
    want=expected(plan)
    read_obs=ints(observed["read"]);after=ints(observed["after"])
    idx=set(plan["indices"])
    changed=[i for i,(a,b) in enumerate(zip(want["after"],after)) if a!=b]
    return dict(matched=want==observed,read_matches=want["read"]==read_obs,
                after_matches=want["after"]==after,wrong_write_positions=changed,
                unselected_difference_positions=[i for i in changed if i not in idx],
                size_matches=len(want["after"])==len(after))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved plan pin")
        _,obs=read(a.observed);r=review(plan,obs)
    except (ValueError,TypeError,OSError,RecursionError,OverflowError):
        p.exit(2,"ordered selection evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
