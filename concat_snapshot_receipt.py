"""Audit bounded in-place array outputs against reads of the approved original buffer."""
import argparse
import hashlib
import json
from pathlib import Path
from scalar_table_search import read

MAX_ITEMS=100000


def integer(v):
    if type(v) is not int or not -(2**63)<=v<2**63:
        raise ValueError("exact signed integer required")
    return v


def index(v,n):
    if type(v) is not int or not 0<=v<n:
        raise ValueError("index outside approved buffer")
    return v


def expected(plan):
    if type(plan) is not dict or set(plan)!={"original","write_indices","segments"}:
        raise ValueError("explicit snapshot and ordered write contract")
    original,writes,segments=(plan[k] for k in ("original","write_indices","segments"))
    if (type(original) is not list or not 1<=len(original)<=MAX_ITEMS or type(writes) is not list
            or not 1<=len(writes)<=len(original) or type(segments) is not list or not 1<=len(segments)<=4096):
        raise ValueError("bounded nonempty contract")
    src=[integer(v) for v in original]
    writes=[index(v,len(src)) for v in writes]
    if len(set(writes))!=len(writes):
        raise ValueError("unique write indices")
    values=[]
    for segment in segments:
        if type(segment) is not dict or len(segment)!=1:
            raise ValueError("explicit segment")
        if set(segment)=={"source_indices"}:
            indices=segment["source_indices"]
            if type(indices) is not list or len(indices)>len(writes)-len(values):
                raise ValueError("source segment extent")
            values.extend(src[index(v,len(src))] for v in indices)
        elif set(segment)=={"literals"}:
            literals=segment["literals"]
            if type(literals) is not list or len(literals)>len(writes)-len(values):
                raise ValueError("literal segment extent")
            values.extend(integer(v) for v in literals)
        else:
            raise ValueError("unknown segment")
    if len(values)!=len(writes):
        raise ValueError("output length vs segment extent")
    result=src[:]
    for i,v in zip(writes,values):
        result[i]=v
    return result,set(writes)


def review(plan,observed):
    want,writes=expected(plan)
    if type(observed) is not list or len(observed)>MAX_ITEMS:
        raise ValueError("bounded observed full buffer")
    got=[integer(x) for x in observed]
    changed=[i for i,(a,b) in enumerate(zip(want,got)) if a!=b]
    wrong_writes=[i for i in changed if i in writes]
    wrong_guards=[i for i in changed if i not in writes]
    return {"matched":len(got)==len(want) and not changed,
            "expected_items":len(want),"observed_items":len(got),
            "wrong_write_indices":wrong_writes,"changed_untouched_indices":wrong_guards,
            "missing_items":max(0,len(want)-len(got)),"extra_items":max(0,len(got)-len(want))}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:
            raise ValueError("approved plan pin")
        _,observed=read(a.observed);r=review(plan,observed)
    except (ValueError,TypeError,OSError,RecursionError,OverflowError):
        p.exit(2,"snapshot evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
