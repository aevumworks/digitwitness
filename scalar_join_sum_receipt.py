"""Exact integer SUM contract for an explicit scalar left join with constant right predicate."""
import argparse,hashlib,json
from pathlib import Path

MAX_ROWS=100000
MAX_BYTES=4*1024*1024

def integer(value):
    if type(value) is not int or not -(2**31)<=value<2**31:
        raise ValueError("int32 value required")
    return value

def roster(values):
    if type(values) is not list or len(values)>MAX_ROWS:raise ValueError("bounded row roster required")
    return [None if v is None else integer(v) for v in values]

def expected(plan):
    if type(plan) is not dict or set(plan)!={"left","right","filter_gt","right_equals"}:
        raise ValueError("explicit source and predicates required")
    left=roster(plan["left"]); right=roster(plan["right"])
    gt=integer(plan["filter_gt"]); key=integer(plan["right_equals"])
    matches=sum(v==key for v in right)
    n=total=0
    for v in left:
        if v is not None and v>gt:n+=1;total+=v
    multiplicity=max(1,matches)
    return {"expected_sum":total*multiplicity if n else None,"eligible_left_rows":n,
            "matching_right_rows":matches,"expected_joined_rows":n*multiplicity}

def review(plan,actual):
    outcome=expected(plan)
    if type(actual) is not dict or actual.get("status") not in ("ok","error","unavailable"):
        raise ValueError("explicit result status required")
    status=actual["status"]
    if status=="ok":
        if set(actual)!={"status","sum"} or not (actual["sum"] is None or type(actual["sum"]) is int and -(2**127)<=actual["sum"]<2**127):
            raise ValueError("exact nullable integer sum required")
        outcome["observed_sum"]=actual["sum"]
        outcome["status"]="match" if actual["sum"]==outcome["expected_sum"] else "differs"
    else:
        if set(actual)!={"status"}:raise ValueError("unexpected unavailable result fields")
        outcome["status"]=status
    return outcome

def read(path):
    with path.open("rb") as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("bounded JSON required")
    return raw

def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate JSON key")
        d[k]=v
    return d

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:
        plan=read(a.plan)
        if hashlib.sha256(plan).hexdigest()!=a.require_plan_sha256:raise ValueError("plan digest mismatch")
        result=review(json.loads(plan,object_pairs_hook=unique),json.loads(read(a.observed),object_pairs_hook=unique))
    except (ValueError,TypeError,OSError,RecursionError):return 2
    print(json.dumps(result,sort_keys=True))
    return 0 if result["status"]=="match" else (1 if result["status"] in ("differs","error") else 2)

if __name__=="__main__":raise SystemExit(main())
