"""Independent right-only semijoin membership and bag multiplicity receipt."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from scalar_table_search import read,MAX_ROWS

def expected(plan):
    if type(plan) is not dict or set(plan)!={"left_ids","right_truth"}:
        raise ValueError("explicit left roster and right Boolean/unknown eligibility")
    left,right=(plan[k] for k in ("left_ids","right_truth"))
    if type(left) is not list or len(left)>MAX_ROWS or any(type(x) is not str or not 1<=len(x)<=256 for x in left) or len(set(left))!=len(left):
        raise ValueError("unique bounded source identities")
    if type(right) is not list or len(right)>MAX_ROWS or any(x is not None and type(x) is not bool for x in right):
        raise ValueError("literal SQL true/false/unknown")
    # For a right-only existence condition, UNKNOWN is not TRUE.
    return list(left) if any(x is True for x in right) else []

def review(plan,observed):
    target=expected(plan)
    if type(observed) is not list or len(observed)>MAX_ROWS or any(type(x) is not str or not 1<=len(x)<=256 for x in observed):
        raise ValueError("bounded observed row IDs")
    wanted,actual=Counter(target),Counter(observed)
    return {"matched":wanted==actual,"expected_count":len(target),"observed_count":len(observed),
            "missing_occurrences":sum((wanted-actual).values()),"extra_occurrences":sum((actual-wanted).values()),
            "duplicate_occurrences":len(observed)-len(actual),"unknown_rows":len(set(actual)-set(plan["left_ids"]))}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved plan pin")
        _,obs=read(a.observed);r=review(plan,obs)
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,"semijoin evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
