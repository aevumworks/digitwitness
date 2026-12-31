"""Review stacked histogram bar origins and extents against approved bin totals."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
from scalar_table_search import read,MAX_ROWS

def ident(v):
    if type(v) is not str or not 1<=len(v)<=128:raise ValueError("bounded bin and layer IDs required")
    return v

def number(v):
    if type(v) is not str or len(v)>64 or not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?",v):
        raise ValueError("literal finite decimal string required")
    return Fraction(v)

def expected(plan):
    if type(plan) is not dict or set(plan)!={"bins","layers","absolute_tolerance"}:raise ValueError("explicit stack contract")
    b,l,tol=(plan[k] for k in ("bins","layers","absolute_tolerance"))
    if type(b) is not list or type(l) is not list or not b or not l or len(b)*len(l)>MAX_ROWS:
        raise ValueError("bounded nonempty stack")
    t=number(tol)
    if not 0<=t<=1:raise ValueError("bounded absolute tolerance")
    bins={}
    for row in b:
        if type(row) is not dict or set(row)!={"id","baseline"}:raise ValueError("bin declaration")
        i=ident(row["id"]);v=number(row["baseline"])
        if i in bins:raise ValueError("duplicate bin declaration")
        bins[i]=v
    wanted={};layers=set()
    for row in l:
        if type(row) is not dict or set(row)!={"id","counts"}:raise ValueError("layer declaration")
        layer=ident(row["id"]);counts=row["counts"]
        if layer in layers or type(counts) is not list or len(counts)!=len(bins):raise ValueError("layer roster")
        layers.add(layer);seen=set()
        for count in counts:
            if type(count) is not dict or set(count)!={"bin","count"}:raise ValueError("bin count")
            i=ident(count["bin"]);v=number(count["count"])
            if i not in bins or i in seen or v<0:raise ValueError("nonnegative complete bin totals required")
            seen.add(i);wanted[layer,i]=(bins[i],v);bins[i]+=v
    return wanted,t

def review(plan,observed):
    wanted,t=expected(plan)
    if type(observed) is not list or len(observed)>MAX_ROWS:raise ValueError("bounded geometry roster")
    actual={};duplicates=0
    for row in observed:
        if type(row) is not dict or set(row)!={"layer","bin","origin","extent"}:raise ValueError("geometry record")
        k=(ident(row["layer"]),ident(row["bin"]));v=(number(row["origin"]),number(row["extent"]))
        if k in actual:duplicates+=1
        else:actual[k]=v
    changed=sorted(k for k in wanted.keys()&actual.keys() if any(abs(a-b)>t for a,b in zip(wanted[k],actual[k])))
    missing=sorted(wanted.keys()-actual.keys());extra=sorted(actual.keys()-wanted.keys())
    negative=sorted(k for k,v in actual.items() if v[1]<0)
    ids=lambda rows:[list(k) for k in rows]
    return {"matched":not (changed or missing or extra or duplicates or negative),"expected_patches":len(wanted),
            "observed_patches":len(observed),"changed_patches":ids(changed),"missing_patches":ids(missing),
            "extra_patches":ids(extra),"negative_extent_patches":ids(negative),"duplicate_occurrences":duplicates}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved pin mismatch")
        _,observed=read(a.observed);r=review(plan,observed)
    except (ValueError,TypeError,OSError,RecursionError,OverflowError):p.exit(2,"stacked histogram evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
