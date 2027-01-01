"""Independent row identity check for narrowly scoped deterministic INT equality filters."""
import argparse
import hashlib
import json
from pathlib import Path


def integer(x):
    return type(x) is int and -2**31<=x<2**31


def expected(plan):
    if type(plan) is not dict or set(plan)!={"kind","target","excluded","rows"}:
        raise ValueError("explicit filter plan")
    kind,target,excluded,rows=(plan[k] for k in ("kind","target","excluded","rows"))
    if not integer(target) or kind not in ("coalesce_false_eq","nullif_eq"):
        raise ValueError("explicit integer equality")
    if kind=="coalesce_false_eq":
        if excluded is not None:raise ValueError("excluded must be null")
    elif not integer(excluded) or excluded==target:
        raise ValueError("distinct non-null same-type constants required")
    if type(rows) is not list or len(rows)>100000:raise ValueError("row budget")
    ids=set();wanted=[]
    for row in rows:
        if (type(row) is not dict or set(row)!={"id","x"} or not integer(row["id"])
            or row["id"] in ids or (row["x"] is not None and not integer(row["x"]))):
            raise ValueError("unique ordinary integer row")
        ids.add(row["id"])
        x=row["x"]
        # Direct evaluation of WHERE TRUE admission, not SQL projection.
        if kind=="nullif_eq" and x==excluded:x=None
        if x is not None and x==target:wanted.append(row["id"])
    return sorted(wanted)


def review(plan,actual):
    wanted=expected(plan)
    if type(actual) is not dict or set(actual)!={"ids"} or type(actual["ids"]) is not list or len(actual["ids"])>100000 or any(not integer(x) for x in actual["ids"]):
        raise ValueError("bounded observed integer roster")
    seen=actual["ids"]
    if len(set(seen))!=len(seen):raise ValueError("duplicate received ID")
    a,b=set(wanted),set(seen)
    return {"matched":seen==wanted,"expected_count":len(wanted),"actual_count":len(seen),
            "missing":sorted(a-b),"extra":sorted(b-a),
            "order_only":a==b and seen!=wanted}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("actual",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    def read(path):
        with path.open("rb") as f:raw=f.read(8*1024*1024+1)
        if len(raw)>8*1024*1024:raise ValueError("byte budget")
        return raw
    def unique(pairs):
        r={}
        for k,v in pairs:
            if k in r:raise ValueError("duplicate JSON key")
            r[k]=v
        return r
    def invalid(_):raise ValueError("invalid number")
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("plan SHA")
        load=lambda b:json.loads(b,object_pairs_hook=unique,parse_constant=invalid)
        result=review(load(raw),load(read(a.actual)))
    except (ValueError,TypeError,OSError,RecursionError):p.exit(2,"filter roster unavailable\n")
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])


if __name__=="__main__":
    raise SystemExit(main())
