"""Read-only, plan-pinned review of Boolean comparison operation traces."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from numpy_comparison_order_receipt import expected

LIMIT=2*1024*1024

def digest(raw):return hashlib.sha256(raw).hexdigest()
def read(path):
    with Path(path).open("rb") as f:raw=f.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError("input byte limit")
    return raw
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate JSON key")
        out[k]=v
    return out
def nonfinite(_):raise ValueError("nonfinite")
def load(raw):
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=nonfinite)
def fields(obj,keys):
    if type(obj) is not dict or set(obj)!=set(keys):raise ValueError("unexpected fields")
def review(plan_raw,pin,trace_raw):
    if not re.fullmatch("[0-9a-f]{64}",pin) or digest(plan_raw)!=pin:
        raise ValueError("unapproved plan")
    plan,trace=load(plan_raw),load(trace_raw)
    fields(plan,("schema","op","dtype","flags","values","schedule"))
    fields(trace,("schema","plan_sha256","steps"))
    if plan["schema"]!="comparison-order-plan-v1" or trace["schema"]!="comparison-order-trace-v1" or trace["plan_sha256"]!=pin:
        raise ValueError("stale or invalid trace")
    oracle=expected(plan["op"],plan["dtype"],plan["flags"],plan["values"])
    schedule,steps=plan["schedule"],trace["steps"]
    if type(schedule) is not list or not 1<=len(schedule)<=128 or any(type(a) is not str or a not in oracle for a in schedule):
        raise ValueError("invalid schedule")
    if type(steps) is not list or len(steps)!=len(schedule):raise ValueError("incomplete step roster")
    issues=[]
    for i,(action,row) in enumerate(zip(schedule,steps)):
        fields(row,("index","action","status","dtype","values"))
        if type(row["index"]) is not int or row["index"]!=i or row["action"]!=action:
            raise ValueError("unmatched step identity")
        if row["status"]=="type_error":
            if row["dtype"] is not None or row["values"] is not None:raise ValueError("invalid error step")
            issues.append({"index":i,"reason":"type_error"})
        elif row["status"]=="returned":
            if type(row["dtype"]) is not str or type(row["values"]) is not list or any(type(v) is not bool for v in row["values"]):
                raise ValueError("explicit Boolean result required")
            if row["dtype"]!="bool" or row["values"]!=oracle[action]:
                issues.append({"index":i,"reason":"result_mismatch"})
        else:raise ValueError("unrecognized step state")
    return {"matches":not issues,"plan_sha256":pin,"trace_sha256":digest(trace_raw),
            "steps":len(steps),"issues":issues}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan");p.add_argument("trace");p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:r=review(read(a.plan),a.require_plan_sha256,read(a.trace))
    except (OSError,ValueError,TypeError,UnicodeError,RecursionError):
        print(json.dumps({"status":"unavailable"}));return 2
    print(json.dumps(r,sort_keys=True));return int(not r["matches"])
if __name__=="__main__":raise SystemExit(main())
