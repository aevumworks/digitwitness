"""Exact group counts and sums after a nullable-key left join, without row expansion."""
import argparse
from collections import Counter
import hashlib,json
from pathlib import Path
from scalar_join_sum_receipt import integer,read,unique,MAX_ROWS

def key(x):
    if x is None:return None
    if type(x) is not str or len(x.encode("utf-8"))>256 or "\0" in x:
        raise ValueError("bounded nullable UTF-8 key required")
    return x

def items(values):
    if type(values) is not list or len(values)>MAX_ROWS:raise ValueError("bounded roster required")
    return values

def expected(plan):
    if type(plan) is not dict or set(plan)!={"left","right"}:raise ValueError("explicit source rosters required")
    counts=Counter(key(r) for r in items(plan["right"]) if r is not None)
    groups={}
    for row in items(plan["left"]):
        if type(row) is not list or len(row)!=2:raise ValueError("left key and amount required")
        k=key(row[0]); amount=None if row[1] is None else integer(row[1])
        # SQL NULL does not join even to a right NULL; an unmatched left row survives.
        mult=max(1,counts[k]) if k is not None else 1
        g=groups.setdefault(k,[0,0,0])
        g[0]+=mult
        if amount is not None:g[1]+=mult;g[2]+=mult*amount
    return {k:(n,valid,total if valid else None) for k,(n,valid,total) in groups.items()}

def observed(rows):
    groups={}
    for row in items(rows):
        if type(row) is not list or len(row)!=4:raise ValueError("key, COUNT(*), COUNT(amount), SUM(amount)")
        k=key(row[0]);n,v,total=row[1:]
        if k in groups or type(n) is not int or type(v) is not int or not 1<=n<=10**10 or not 0<=v<=n:
            raise ValueError("unique group and bounded counts required")
        if (v==0 and total is not None) or (v>0 and (type(total) is not int or not -(2**127)<=total<2**127)):
            raise ValueError("nullable exact sum required")
        groups[k]=(n,v,total)
    return groups

def review(plan,rows):
    exp=expected(plan);got=observed(rows)
    missing=[];extra=[];differences=[]
    fields=("joined_rows","nonnull_values","sum")
    for k,vals in exp.items():
        if k not in got:missing.append(k)
        elif got[k]!=vals:
            differences.append({"key":k,"fields":[f for f,a,b in zip(fields,vals,got[k]) if a!=b],
                                "expected":list(vals),"observed":list(got[k])})
    for k in got:
        if k not in exp:extra.append(k)
    return {"matched":not(missing or extra or differences),"expected_groups":len(exp),"observed_groups":len(got),
            "expected_joined_rows":sum(v[0] for v in exp.values()),"observed_joined_rows":sum(v[0] for v in got.values()),
            "missing_keys":missing,"unexpected_keys":extra,"differences":differences}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:
        source=read(a.plan)
        if hashlib.sha256(source).hexdigest()!=a.require_plan_sha256:raise ValueError("approved digest")
        result=review(json.loads(source,object_pairs_hook=unique),json.loads(read(a.observed),object_pairs_hook=unique))
    except (ValueError,TypeError,OSError,RecursionError):return 2
    print(json.dumps(result,sort_keys=True,ensure_ascii=True));return int(not result["matched"])
if __name__=="__main__":raise SystemExit(main())
