"""DuckDB comparison-equivalent intervals in explicitly selected nested element types.

This is the fixed comparison convention (30-day month, 24-hour day),
not calendar arithmetic, timestamp conversion, or physical storage identity.
"""
import argparse
import hashlib
import json
from pathlib import Path
from scalar_table_search import read,MAX_ROWS

DAY_US=86400000000
def equivalence(item,kind):
    if type(item) is not dict or set(item)!={"interval","key"}:
        raise ValueError("explicit interval and wrapper key")
    v,key=item["interval"],item["key"]
    if type(v) is not list or len(v)!=3 or any(type(x) is not int or not -(2**63)<=x<=2**63-1 for x in v):
        raise ValueError("integer months, days, microseconds")
    m,d,us=v
    if not -(2**31)<=m<2**31 or not -(2**31)<=d<2**31:raise ValueError("month/day component range")
    if kind in ("union","map","struct"):
        if type(key) is not str or not 1<=len(key)<=256:raise ValueError("explicit wrapper key")
    elif kind in ("interval","list"):
        if key is not None:raise ValueError("no wrapper key")
    else:raise ValueError("unsupported wrapper")
    return (kind,key,(30*m+d)*DAY_US+us)

def expected(plan):
    if type(plan) is not dict or set(plan)!={"kind","left","right"} or plan["kind"] not in ("union","map","struct","interval","list"):
        raise ValueError("independently approved non-null element rosters")
    kind=plan["kind"]
    if any(type(plan[x]) is not list or len(plan[x])>MAX_ROWS for x in ("left","right")):raise ValueError("roster bounds")
    # Index the smaller roster. Consume and validate every item, even after
    # both outcomes are known. In the right-indexed case, removal tracks
    # exact distinct matches without building a second set.
    left,right=plan["left"],plan["right"]
    has_any=False
    if len(left)<=len(right):
        members={equivalence(x,kind) for x in left}
        has_all=True
        for item in right:
            present=equivalence(item,kind) in members
            has_any|=present
            has_all&=present
    else:
        remaining={equivalence(x,kind) for x in right}
        for item in left:
            key=equivalence(item,kind)
            if key in remaining:
                has_any=True
                remaining.remove(key)
        has_all=not remaining
    return {"has_any":has_any,"has_all":has_all}

def review(plan,observed):
    target=expected(plan)
    if type(observed) is not dict or set(observed)!={"has_any","has_all"} or any(type(v) is not bool for v in observed.values()):
        raise ValueError("explicit nonnull results")
    return {"matched":target==observed,"expected":target,"observed":observed,
            "different_fields":[k for k in target if target[k]!=observed[k]]}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observed",type=Path);p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("plan pin")
        _,obs=read(a.observed);r=review(plan,obs)
    except (ValueError,OSError,TypeError,RecursionError):p.exit(2,"interval membership evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
