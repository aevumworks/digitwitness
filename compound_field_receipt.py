"""Read-only receipt for a selected nested integer record-field replacement."""
import argparse
import hashlib
import json
from pathlib import Path
from scalar_table_search import read


def shape(value, depth=0):
    if type(value) is int and -(2**63)<=value<2**63:return "int"
    if type(value) is not dict or depth>=3 or not 1<=len(value)<=16:
        raise ValueError("bounded nested signed integer record required")
    if any(type(k) is not str or not k or len(k)>80 for k in value):
        raise ValueError("named record fields required")
    return {k:shape(v,depth+1) for k,v in value.items()}


def expected(plan):
    if type(plan) is not dict or set(plan)!={"before","field","start","replacement"}:
        raise ValueError("explicit source, top field, start and replacement required")
    before,field,start,repl=(plan[k] for k in ("before","field","start","replacement"))
    if type(before) is not list or not 1<=len(before)<=10000 or type(repl) is not list or not repl:
        raise ValueError("bounded nonempty records and replacement")
    if type(start) is not int or not 0<=start<=len(before)-len(repl) or type(field) is not str:
        raise ValueError("in-range contiguous selection")
    schema=shape(before[0])
    if type(schema) is not dict or type(schema.get(field)) is not dict:
        raise ValueError("target must be a compound top-level field")
    if any(shape(row)!=schema for row in before) or any(shape(row)!=schema[field] for row in repl):
        raise ValueError("consistent source and replacement shapes")
    result=before.copy()
    for i,item in enumerate(repl,start):result[i]={**before[i],field:item}
    return result,schema


def differences(a,b,path=()):
    if type(a) is dict:
        for key in sorted(a):yield from differences(a[key],b[key],path+(key,))
    elif a!=b:yield list(path)


def review(plan,observed):
    want,schema=expected(plan)
    if type(observed) is not dict or set(observed)!={"producer_completed","after"} or type(observed["producer_completed"]) is not bool:
        raise ValueError("actual completion and full reopened records required")
    after=observed["after"]
    if type(after) is not list or len(after)>10000 or any(shape(row)!=schema for row in after):
        raise ValueError("complete observed records must follow approved schema")
    selected=range(plan["start"],plan["start"]+len(plan["replacement"]))
    changed=[{"row":i,"fields":path} for i,(a,b) in enumerate(zip(want,after)) for path in differences(a,b)]
    guard=[x for x in changed if x["row"] not in selected or x["fields"][0]!=plan["field"]]
    exact=len(want)==len(after) and not changed
    return {"matched":exact and observed["producer_completed"],"after_matches":exact,
            "producer_completed":observed["producer_completed"],"row_count_matches":len(want)==len(after),
            "wrong_fields":changed,"guard_differences":guard}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observed",type=Path);p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved plan pin")
        _,obs=read(a.observed);r=review(plan,obs)
    except (ValueError,TypeError,OSError,RecursionError,OverflowError):p.exit(2,"compound field evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
