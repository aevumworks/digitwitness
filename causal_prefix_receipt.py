"""Check paired same-length token outputs against a pinned causal prefix contract."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re

NUM=re.compile(r"-?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE]([+-]?[0-9]+))?\Z")


def number(value):
    if type(value) is int and abs(value)<=10**100:return Fraction(value)
    m=NUM.fullmatch(value) if type(value) is str and len(value)<=64 else None
    if not m or (m.group(1) and abs(int(m.group(1)))>100):raise ValueError("finite bounded decimal required")
    return Fraction(value)


def tokens(value):
    if type(value) is not list or not 2<=len(value)<=1024 or any(type(v) is not int or not 0<=v<=2**32-1 for v in value):
        raise ValueError("bounded token roster")
    return value


def matrix(observed,wanted,features):
    if type(observed) is not dict or set(observed)!={"tokens","vectors"} or tokens(observed["tokens"])!=wanted:
        raise ValueError("observation token roster differs")
    rows=observed["vectors"]
    if type(rows) is not list or len(rows)!=len(wanted) or any(type(row) is not list or len(row)!=features for row in rows):
        raise ValueError("observation shape differs")
    return [[number(x) for x in row] for row in rows]


def review(plan,actual):
    if type(plan) is not dict or set(plan)!={"atol","features","cases"}:
        raise ValueError("explicit prefix plan")
    tol=number(plan["atol"]);features=plan["features"];cases=plan["cases"]
    if tol<0 or type(features) is not int or not 1<=features<=256 or type(cases) is not list or not 1<=len(cases)<=128:
        raise ValueError("bounded plan")
    if type(actual) is not dict or set(actual)!={"cases"} or type(actual["cases"]) is not list or len(actual["cases"])>256:
        raise ValueError("bounded observation roster")
    obs={}
    for row in actual["cases"]:
        if type(row) is not dict or set(row)!={"id","base","variant"} or type(row["id"]) is not str or not row["id"] or len(row["id"])>128 or row["id"] in obs:
            raise ValueError("unique observation IDs")
        obs[row["id"]]=row
    ids=set();out=[];cells=0
    for case in cases:
        if type(case) is not dict or set(case)!={"id","base_tokens","variant_tokens"} or type(case["id"]) is not str or not case["id"] or len(case["id"])>128 or case["id"] in ids:
            raise ValueError("unique explicit case")
        ident=case["id"];ids.add(ident)
        a,b=tokens(case["base_tokens"]),tokens(case["variant_tokens"])
        if len(a)!=len(b):raise ValueError("same-length pair required")
        p=next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),len(a))
        if not 0<p<len(a):raise ValueError("shared nonempty prefix and changed suffix required")
        cells+=2*len(a)*features
        if cells>2_000_000:raise ValueError("total cell budget")
        rec=obs.pop(ident,None)
        if rec is None:
            out.append({"id":ident,"prefix":p,"status":"missing"});continue
        ma,mb=matrix(rec["base"],a,features),matrix(rec["variant"],b,features)
        first=None;sensitive=False
        max_prefix=Fraction(0)
        for i,(x,y) in enumerate(zip(ma,mb)):
            for j,(u,v) in enumerate(zip(x,y)):
                d=abs(u-v)
                if i<p:
                    max_prefix=max(max_prefix,d)
                    if d>tol and first is None:first=[i,j]
                elif d>tol:sensitive=True
        status="changed_prefix" if first is not None else "match" if sensitive else "inconclusive"
        out.append({"id":ident,"prefix":p,"status":status,"first_changed":first,
                    "max_prefix_delta":str(max_prefix),"suffix_sensitive":sensitive})
    failures=bool(obs) or any(r["status"] in ("missing","changed_prefix") for r in out)
    code=1 if failures else 2 if any(r["status"]=="inconclusive" for r in out) else 0
    return {"matched":None if code==2 else code==0,"extra_ids":sorted(obs),"cases":out},code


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
            if k in r:raise ValueError("duplicate JSON member")
            r[k]=v
        return r
    def invalid(_):raise ValueError("invalid number")
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("plan SHA mismatch")
        load=lambda b:json.loads(b,parse_float=str,parse_constant=invalid,object_pairs_hook=unique)
        r,code=review(load(raw),load(read(a.actual)))
    except (ValueError,TypeError,OSError,RecursionError):p.exit(2,"prefix evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return code


if __name__=="__main__":
    raise SystemExit(main())
