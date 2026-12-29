"""Check an independently approved eligible roster against complementary SQL outputs."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from scalar_table_search import read,MAX_ROWS

def ids(x):
    if type(x) is not list or len(x)>MAX_ROWS or any(type(i) is not str or not 1<=len(i)<=256 for i in x):
        raise ValueError("bounded row IDs required")
    return x

def review(plan,observed):
    if type(plan) is not dict or set(plan)!={"left_ids"} or type(observed) is not dict or set(observed)!={"semi","anti"}:
        raise ValueError("explicit roster and two outputs")
    source=ids(plan["left_ids"]);a=ids(observed["semi"]);b=ids(observed["anti"])
    if len(set(source))!=len(source):raise ValueError("unique source IDs required")
    wanted=Counter(source);actual=Counter(a)+Counter(b)
    return {"matched":wanted==actual,"source_rows":len(source),"semi_rows":len(a),"anti_rows":len(b),
            "missing_occurrences":sum((wanted-actual).values()),"extra_occurrences":sum((actual-wanted).values()),
            "overlap_ids":len(set(a)&set(b)),"duplicate_semi":len(a)-len(set(a)),
            "duplicate_anti":len(b)-len(set(b)),"unknown_ids":len(set(actual)-set(wanted)),
            "predicate_semantics_verified":False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved plan pin")
        _,obs=read(a.observed);r=review(plan,obs)
    except (ValueError,OSError,TypeError,RecursionError):p.exit(2,"partition evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
