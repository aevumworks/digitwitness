"""Review grouped integer left-join values by stable row ID and explicit null policy."""
import argparse,hashlib,json
from pathlib import Path
from scalar_table_search import read,MAX_ROWS

def ident(v):
    if type(v) is not str or not 1<=len(v)<=256:raise ValueError("literal row ID required")
    return v

def key(v,width):
    if type(v) is not list or len(v)!=width:raise ValueError("compound key width")
    if any(x is not None and not (type(x) is str and len(x)<=256 or type(x) is int and -(1<<63)<=x<(1<<63)) for x in v):
        raise ValueError("literal supported key values only")
    return tuple(v)

def integer(v):
    if type(v) is not int or not -(1<<63)<=v<(1<<63):raise ValueError("integer source amount required")
    return v

def expected(plan):
    if type(plan) is not dict or set(plan)!={"width","include_null_groups","match_nulls","source","left"}:raise ValueError("explicit grouped join contract required")
    width=plan["width"]
    if type(width) is not int or not 1<=width<=4 or any(type(plan[k]) is not bool for k in ("include_null_groups","match_nulls")):
        raise ValueError("key width/null policy")
    source,left=plan["source"],plan["left"]
    if type(source) is not list or type(left) is not list or len(source)+len(left)>MAX_ROWS:raise ValueError("bounded roster")
    groups={};ids=set()
    for row in source:
        if type(row) is not dict or set(row)!={"id","key","value"}:raise ValueError("source row")
        i=ident(row["id"]);k=key(row["key"],width);v=integer(row["value"])
        if i in ids:raise ValueError("duplicate source row")
        ids.add(i)
        if None in k and not plan["include_null_groups"]:continue
        groups[k]=groups.get(k,0)+v
    result={}
    for row in left:
        if type(row) is not dict or set(row)!={"id","key"}:raise ValueError("left row")
        i=ident(row["id"]);k=key(row["key"],width)
        if i in result:raise ValueError("duplicate left row")
        result[i]=None if None in k and not plan["match_nulls"] else groups.get(k)
    return result

def review(plan,observed):
    wanted=expected(plan)
    if type(observed) is not list or len(observed)>MAX_ROWS:raise ValueError("bounded observations")
    actual={};duplicates=0
    for row in observed:
        if type(row) is not dict or set(row)!={"id","value"}:raise ValueError("observed row")
        i=ident(row["id"]);v=row["value"]
        if v is not None and (type(v) is not int or abs(v)>MAX_ROWS*(1<<63)):raise ValueError("literal bounded integer result required")
        if i in actual:duplicates+=1
        else:actual[i]=v
    changed=sorted(i for i in wanted.keys()&actual.keys() if wanted[i]!=actual[i])
    missing=sorted(wanted.keys()-actual.keys());extra=sorted(actual.keys()-wanted.keys())
    return {"matched":not (changed or missing or extra or duplicates),"rows":len(wanted),"observed_rows":len(observed),
            "changed_ids":changed,"missing_ids":missing,"extra_ids":extra,"duplicate_occurrences":duplicates}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observed",type=Path);p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved digest mismatch")
        _,o=read(a.observed);r=review(plan,o)
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,"grouped join evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
