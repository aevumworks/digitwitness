"""Review a Boolean mode result against explicit source validity and slice admission."""
import argparse
import hashlib
import json
from pathlib import Path
from scalar_table_search import read

MAX_ITEMS=100000


def expected(plan):
    if type(plan) is not dict or set(plan)!={"source","offset","length","n","skip_nulls","min_count"}:
        raise ValueError("explicit slice mode contract")
    source,offset,length,n,skip,minimum=(plan[k] for k in ("source","offset","length","n","skip_nulls","min_count"))
    if (type(source) is not list or len(source)>MAX_ITEMS or any(v is not None and type(v) is not bool for v in source)
            or type(offset) is not int or type(length) is not int or not 0<=offset<=len(source)
            or not 0<=length<=len(source)-offset or type(n) is not int or not 1<=n<=2
            or type(skip) is not bool or type(minimum) is not int or not 0<=minimum<=MAX_ITEMS):
        raise ValueError("bounded boolean and null slice contract")
    vals=source[offset:offset+length]
    false_count=sum(v is False for v in vals)
    true_count=sum(v is True for v in vals)
    valid=false_count+true_count
    eligible=valid>0 and valid>=minimum and (skip or valid==length)
    modes=[]
    if eligible:
        modes=[{"mode":v,"count":c} for v,c in sorted(((False,false_count),(True,true_count)),key=lambda x:(-x[1],x[0])) if c][:n]
    return modes,valid,eligible


def review(plan,observed):
    want,valid,eligible=expected(plan)
    if type(observed) is not list or len(observed)>2:
        raise ValueError("bounded observed mode roster")
    seen=set()
    for row in observed:
        if (type(row) is not dict or set(row)!={"mode","count"} or type(row["mode"]) is not bool
                or type(row["count"]) is not int or not 1<=row["count"]<=MAX_ITEMS or row["mode"] in seen):
            raise ValueError("distinct boolean mode counts")
        seen.add(row["mode"])
    return {"matched":observed==want,"approved_non_null_count":valid,"approved_slice_length":plan["length"],
            "required_min_count":plan["min_count"],"eligible":eligible,
            "observed_empty":not observed,"admission_mismatch":bool(observed)!=eligible,
            "expected_modes":want,"observed_modes":observed}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:
            raise ValueError("approved plan pin")
        _,observed=read(a.observed);r=review(plan,observed)
    except (ValueError,TypeError,OSError,RecursionError,OverflowError):
        p.exit(2,"boolean mode evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
