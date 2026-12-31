"""Exact partial means, denominators and combined mean for explicit integer masks."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re

LIMIT=4*1024*1024

def summarize(values,excluded):
    if type(values) is not list or type(excluded) is not list or not 1<=len(values)<=100000 or len(values)!=len(excluded):
        raise ValueError("bounded paired value/mask roster required")
    if any(type(x) is not int or abs(x)>10**12 for x in values) or any(type(x) is not bool for x in excluded):
        raise ValueError("integer samples and explicit boolean exclusion mask required")
    count=sum(not m for m in excluded)
    if not count:raise ValueError("nonempty included sample required")
    return sum(x for x,m in zip(values,excluded) if not m),count

def rational(value):
    if (type(value) is not str or len(value)>64 or
            not re.fullmatch(r"-?[0-9]{1,32}(?:\.[0-9]{1,30}|/[1-9][0-9]{0,30})?",value)):
        raise ValueError("bounded exact rational number string required")
    return Fraction(value)

def review(groups,observed):
    if type(groups) is not list or type(observed) is not list or not 1<=len(groups)<=128 or len(groups)!=len(observed):
        raise ValueError("explicit equal group roster required")
    total_num=0;total_count=0;actual_num=Fraction(0);actual_count=0;total_samples=0
    seen=set();wrong_mean=[];wrong_count=[]
    for g,o in zip(groups,observed):
        if type(g) is not dict or set(g)!={"id","values","excluded"} or type(o) is not dict or set(o)!={"id","mean","count"}:
            raise ValueError("explicit group declarations required")
        key=g["id"]
        if type(key) is not str or not 1<=len(key)<=128 or key in seen or o["id"]!=key:
            raise ValueError("same unique ordered group identities required")
        seen.add(key)
        num,count=summarize(g["values"],g["excluded"])
        total_samples+=len(g["values"])
        if total_samples>100000:raise ValueError("aggregate sample budget")
        if type(o["count"]) is not int or not 1<=o["count"]<=100000:
            raise ValueError("bounded positive count required")
        mean=rational(o["mean"])
        if mean!=Fraction(num,count):wrong_mean.append(key)
        if o["count"]!=count:wrong_count.append(key)
        total_num+=num;total_count+=count;actual_num+=mean*o["count"];actual_count+=o["count"]
    wanted=Fraction(total_num,total_count);actual=actual_num/actual_count
    return {"match":not(wrong_mean or wrong_count),"wrong_mean_ids":wrong_mean,"wrong_count_ids":wrong_count,
            "expected_combined":str(wanted),"observed_combined":str(actual),"combined_match":wanted==actual}

def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate field")
        out[k]=v
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observed",type=Path);p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    def read(path):
        with path.open("rb") as f:raw=f.read(LIMIT+1)
        if len(raw)>LIMIT:raise ValueError("byte budget")
        return raw
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("plan pin")
        r=review(json.loads(raw,object_pairs_hook=unique),json.loads(read(a.observed),object_pairs_hook=unique))
    except (ValueError,TypeError,OSError,RecursionError):p.exit(2,"masked mean evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["match"])
if __name__=="__main__":raise SystemExit(main())
